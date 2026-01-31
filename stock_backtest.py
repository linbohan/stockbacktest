#!/usr/bin/env python3
"""
股票回测系统
基于给定股票列表进行回测，生成收益报告
"""
import sys
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import pandas as pd
import numpy as np
import tushare as ts
from loguru import logger
import json
import time


class StockBacktester:
    """股票回测器"""

    def __init__(self, tushare_token: str, initial_capital: float = 10000000.0):
        """
        初始化回测器

        Args:
            tushare_token: Tushare API token
            initial_capital: 初始资金，默认1000万
        """
        self.initial_capital = initial_capital
        self.current_capital = initial_capital
        self.positions: Dict[str, Dict] = {}
        self.trade_records: List[Dict] = []
        self.daily_records: List[Dict] = []
        self.cash = initial_capital
        self.holdings_count = 0
        self.max_holdings = 10
        self.position_size_ratio = 0.1

        ts.set_token(tushare_token)
        self.pro = ts.pro_api()
        self.stock_name_to_code_cache: Dict[str, str] = {}
        
        self.daily_basic_cache: Dict[str, Dict] = {}
        self.last_request_time = 0
        self.request_interval = 0.3

        logger.info(f"回测器初始化完成，初始资金: {initial_capital:,.2f} 元")

    def _build_stock_name_cache(self) -> None:
        """构建股票名称到代码的缓存映射"""
        try:
            logger.info("开始构建股票名称到代码的映射...")
            df = self.pro.stock_basic(exchange='', list_status='L', fields='ts_code,name')
            if not df.empty:
                self.stock_name_to_code_cache = {
                    row['name']: row['ts_code']
                    for _, row in df.iterrows()
                }
                logger.info(f"股票名称映射构建完成，共 {len(self.stock_name_to_code_cache)} 只股票")
            else:
                logger.warning("未能获取股票基本信息")
        except Exception as e:
            logger.error(f"构建股票名称映射失败: {e}")

    def find_code_by_name(self, stock_name: str) -> Optional[str]:
        """
        根据股票名称查找股票代码

        Args:
            stock_name: 股票名称

        Returns:
            股票代码，如果未找到则返回None
        """
        if not self.stock_name_to_code_cache:
            self._build_stock_name_cache()

        return self.stock_name_to_code_cache.get(stock_name)

    def get_stock_kline(self, ts_code: str, start_date: str, end_date: str) -> Optional[pd.DataFrame]:
        """
        获取股票K线数据

        Args:
            ts_code: 股票代码 (格式: 000001.SZ)
            start_date: 开始日期 (格式: 20250101)
            end_date: 结束日期 (格式: 20251231)

        Returns:
            K线数据DataFrame，包含日期、开盘价、收盘价、最高价、最低价、成交量等
        """
        try:
            df = self.pro.daily(ts_code=ts_code, start_date=start_date, end_date=end_date)
            if df.empty:
                logger.warning(f"股票 {ts_code} 无K线数据")
                return None
            df = df.sort_values('trade_date').reset_index(drop=True)
            return df
        except Exception as e:
            logger.error(f"获取股票 {ts_code} K线数据失败: {e}")
            return None

    def get_stock_daily_basic(self, ts_code: str, trade_date: str) -> Optional[Dict]:
        """
        获取股票每日基本面数据（市值）

        Args:
            ts_code: 股票代码
            trade_date: 交易日期

        Returns:
            包含市值等信息的字典
        """
        cache_key = f"{ts_code}_{trade_date}"
        if cache_key in self.daily_basic_cache:
            return self.daily_basic_cache[cache_key]
        
        current_time = time.time()
        time_since_last_request = current_time - self.last_request_time
        if time_since_last_request < self.request_interval:
            time.sleep(self.request_interval - time_since_last_request)
        
        try:
            df = self.pro.daily_basic(ts_code=ts_code, trade_date=trade_date)
            self.last_request_time = time.time()
            
            if df.empty:
                logger.warning(f"股票 {ts_code} 在日期 {trade_date} 无基本面数据")
                return None
            
            result = df.iloc[0].to_dict()
            self.daily_basic_cache[cache_key] = result
            return result
        except Exception as e:
            logger.error(f"获取股票 {ts_code} 基本面数据失败: {e}")
            return None

    def calculate_ma5(self, df: pd.DataFrame, current_index: int) -> Optional[float]:
        """
        计算M5（5日均线）

        Args:
            df: K线数据
            current_index: 当前日期的索引

        Returns:
            M5值，如果数据不足则返回None
        """
        if current_index < 4:
            return None
        close_prices = df['close'].iloc[current_index-4:current_index+1].values
        return np.mean(close_prices)

    def calculate_ma10(self, df: pd.DataFrame, current_index: int) -> Optional[float]:
        """
        计算M10（10日均线）

        Args:
            df: K线数据
            current_index: 当前日期的索引

        Returns:
            M10值，如果数据不足则返回None
        """
        if current_index < 9:
            return None
        close_prices = df['close'].iloc[current_index-9:current_index+1].values
        return np.mean(close_prices)

    def calculate_ma30(self, df: pd.DataFrame, current_index: int) -> Optional[float]:
        """
        计算M30（30日均线）

        Args:
            df: K线数据
            current_index: 当前日期的索引

        Returns:
            M30值，如果数据不足则返回None
        """
        if current_index < 29:
            return None
        close_prices = df['close'].iloc[current_index-29:current_index+1].values
        return np.mean(close_prices)

    def calculate_ma60(self, df: pd.DataFrame, current_index: int) -> Optional[float]:
        """
        计算M60（60日均线）

        Args:
            df: K线数据
            current_index: 当前日期的索引

        Returns:
            M60值，如果数据不足则返回None
        """
        if current_index < 59:
            return None
        close_prices = df['close'].iloc[current_index-59:current_index+1].values
        return np.mean(close_prices)

    def is_limit_up(self, df: pd.DataFrame, index: int) -> bool:
        """
        判断是否涨停

        Args:
            df: K线数据
            index: 当前日期的索引

        Returns:
            是否涨停
        """
        row = df.iloc[index]
        open_price = row['open']
        close_price = row['close']
        pre_close = row['pre_close']

        if pre_close <= 0:
            return False

        limit_up_price = pre_close * 1.1

        return abs(open_price - limit_up_price) < 0.01 or abs(close_price - limit_up_price) < 0.01

    def format_ts_code(self, stock_code: str) -> str:
        """
        格式化股票代码为tushare格式

        Args:
            stock_code: 股票代码（如：600000）

        Returns:
            格式化后的代码（如：600000.SH）
        """
        code = str(stock_code).strip()
        if code.startswith('6') or code.startswith('5'):
            return f"{code}.SH"
        elif code.startswith('0') or code.startswith('3') or code.startswith('30'):
            return f"{code}.SZ"
        else:
            return code

    def buy_stock(self, ts_code: str, date: str, price: float, amount: float, reason: str) -> bool:
        """
        买入股票

        Args:
            ts_code: 股票代码
            date: 交易日期
            price: 买入价格
            amount: 买入金额
            reason: 买入原因

        Returns:
            是否买入成功
        """
        if self.holdings_count >= self.max_holdings:
            logger.warning(f"持仓已达上限 {self.max_holdings} 只，无法买入 {ts_code}")
            return False

        if amount > self.cash:
            logger.warning(f"资金不足，无法买入 {ts_code}，需要 {amount:,.2f}，可用 {self.cash:,.2f}")
            return False

        shares = int(amount / price / 100) * 100
        if shares == 0:
            logger.warning(f"买入金额不足1手，无法买入 {ts_code}")
            return False

        actual_amount = shares * price
        self.cash -= actual_amount
        self.positions[ts_code] = {
            'shares': shares,
            'cost_price': price,
            'cost_amount': actual_amount,
            'buy_date': date,
            'buy_reason': reason
        }
        self.holdings_count += 1

        trade_record = {
            'date': date,
            'ts_code': ts_code,
            'action': 'buy',
            'price': price,
            'shares': shares,
            'amount': actual_amount,
            'reason': reason,
            'cash_after': self.cash,
            'holdings_count': self.holdings_count
        }
        self.trade_records.append(trade_record)

        logger.info(f"买入 {ts_code}: {shares} 股 @ {price:.2f}, 金额: {actual_amount:,.2f}, 原因: {reason}")
        return True

    def sell_stock(self, ts_code: str, date: str, price: float, reason: str) -> bool:
        """
        卖出股票

        Args:
            ts_code: 股票代码
            date: 交易日期
            price: 卖出价格
            reason: 卖出原因

        Returns:
            是否卖出成功
        """
        if ts_code not in self.positions:
            logger.warning(f"未持有股票 {ts_code}")
            return False

        position = self.positions[ts_code]
        shares = position['shares']
        amount = shares * price
        cost_amount = position['cost_amount']
        profit = amount - cost_amount
        profit_ratio = (profit / cost_amount) * 100 if cost_amount > 0 else 0

        self.cash += amount
        del self.positions[ts_code]
        self.holdings_count -= 1

        trade_record = {
            'date': date,
            'ts_code': ts_code,
            'action': 'sell',
            'price': price,
            'shares': shares,
            'amount': amount,
            'cost_amount': cost_amount,
            'profit': profit,
            'profit_ratio': profit_ratio,
            'reason': reason,
            'cash_after': self.cash,
            'holdings_count': self.holdings_count
        }
        self.trade_records.append(trade_record)

        logger.info(f"卖出 {ts_code}: {shares} 股 @ {price:.2f}, 盈亏: {profit:,.2f} ({profit_ratio:.2f}%), 原因: {reason}")
        return True

    def calculate_portfolio_value(self, date: str, prices: Dict[str, float]) -> float:
        """
        计算组合总价值

        Args:
            date: 日期
            prices: 各股票当前价格字典

        Returns:
            组合总价值
        """
        holdings_value = sum(
            pos['shares'] * prices.get(ts_code, pos['cost_price'])
            for ts_code, pos in self.positions.items()
        )
        return self.cash + holdings_value

    def run_backtest(self, stock_signals: List[Dict], start_date: str, end_date: str, sell_strategy: str = 'M5') -> Dict:
        """
        运行回测

        Args:
            stock_signals: 股票信号列表，格式: [{'date': '20250101', 'code': '600000', 'name': '股票名'}, ...]
            start_date: 回测开始日期
            end_date: 回测结束日期
            sell_strategy: 卖出策略，'M5' 或 'M10'

        Returns:
            回测结果字典
        """
        logger.info(f"开始回测，时间范围: {start_date} - {end_date}, 卖出策略: {sell_strategy}")

        trade_calendar = self.pro.trade_cal(exchange='SSE', start_date=start_date, end_date=end_date)
        trade_calendar = trade_calendar[trade_calendar['is_open'] == 1]['cal_date'].tolist()
        trade_calendar = sorted(trade_calendar)

        if not trade_calendar:
            logger.error("未获取到交易日历")
            return {}

        pending_signals = stock_signals.copy()
        previous_trade_date = None

        for i, trade_date in enumerate(trade_calendar):
            logger.info(f"处理交易日: {trade_date} ({i+1}/{len(trade_calendar)})")

            today_buy_signals = []
            if previous_trade_date:
                today_buy_signals = [s for s in pending_signals if s['date'] == previous_trade_date]
                pending_signals = [s for s in pending_signals if s['date'] != previous_trade_date]

            df_list = []
            for signal in today_buy_signals:
                ts_code = self.format_ts_code(signal['code'])
                df = self.get_stock_kline(ts_code, start_date, trade_date)
                
                if df is None or df.empty:
                    logger.warning(f"股票代码 {ts_code} ({signal['name']}) 无K线数据，尝试根据名称查找代码")
                    found_code = self.find_code_by_name(signal['name'])
                    if found_code:
                        logger.info(f"根据名称 '{signal['name']}' 找到股票代码: {found_code}")
                        df = self.get_stock_kline(found_code, start_date, trade_date)
                        if df is not None and not df.empty:
                            ts_code = found_code
                        else:
                            logger.warning(f"股票 {found_code} ({signal['name']}) 仍无K线数据，跳过")
                            continue
                    else:
                        logger.warning(f"未找到股票 '{signal['name']}' 的代码，跳过")
                        continue
                
                df_list.append((signal, ts_code, df))

            for ts_code in list(self.positions.keys()):
                if ts_code not in [code for _, code, _ in df_list]:
                    df = self.get_stock_kline(ts_code, start_date, trade_date)
                    if df is not None and not df.empty:
                        df_list.append(({'name': ts_code, 'code': ts_code}, ts_code, df))

            current_prices = {}
            ma_values = {}
            market_caps = {}

            for signal, ts_code, df in df_list:
                if trade_date in df['trade_date'].values:
                    idx = df[df['trade_date'] == trade_date].index[0]
                    current_prices[ts_code] = df.iloc[idx]['close']
                    
                    if sell_strategy == 'M5':
                        ma_values[ts_code] = self.calculate_ma5(df, idx)
                    elif sell_strategy == 'M10':
                        ma_values[ts_code] = self.calculate_ma10(df, idx)
                    elif sell_strategy == 'M30':
                        ma_values[ts_code] = self.calculate_ma30(df, idx)
                    elif sell_strategy == 'M60':
                        ma_values[ts_code] = self.calculate_ma60(df, idx)

                    basic_info = self.get_stock_daily_basic(ts_code, trade_date)
                    if basic_info:
                        market_caps[ts_code] = basic_info.get('total_mv', 0)
                else:
                    logger.warning(f"股票 {ts_code} ({signal['name']}) 在日期 {trade_date} 无K线数据，跳过买入")

            sorted_stocks = sorted(
                [(ts_code, market_caps.get(ts_code, 0)) for ts_code in current_prices.keys()],
                key=lambda x: x[1],
                reverse=True
            )

            for ts_code, _ in sorted_stocks:
                if ts_code in self.positions:
                    continue

                if self.holdings_count >= self.max_holdings:
                    break

                if ts_code not in current_prices:
                    continue

                for signal, signal_ts_code, df in df_list:
                    if signal_ts_code == ts_code:
                        if trade_date in df['trade_date'].values:
                            idx = df[df['trade_date'] == trade_date].index[0]
                            if not self.is_limit_up(df, idx):
                                buy_amount = self.current_capital * self.position_size_ratio
                                self.buy_stock(ts_code, trade_date, df.iloc[idx]['open'], buy_amount, f"信号买入: {signal['name']}")
                            break

            for ts_code in list(self.positions.keys()):
                if ts_code not in current_prices:
                    continue

                ma_value = ma_values.get(ts_code)
                if ma_value is None:
                    continue

                position = self.positions[ts_code]
                buy_date = position.get('buy_date', '')
                
                if buy_date == trade_date:
                    continue

                if current_prices[ts_code] < ma_value:
                    sell_reason = f"2:45 股价低于{sell_strategy}"
                    self.sell_stock(ts_code, trade_date, current_prices[ts_code], sell_reason)

            portfolio_value = self.calculate_portfolio_value(trade_date, current_prices)
            daily_record = {
                'date': trade_date,
                'cash': self.cash,
                'holdings_value': portfolio_value - self.cash,
                'total_value': portfolio_value,
                'holdings_count': self.holdings_count,
                'positions': list(self.positions.keys())
            }
            self.daily_records.append(daily_record)

            logger.info(f"日期 {trade_date}: 总资产 {portfolio_value:,.2f}, 现金 {self.cash:,.2f}, 持仓数 {self.holdings_count}")

            previous_trade_date = trade_date

        final_value = self.calculate_portfolio_value(trade_date, current_prices)
        total_return = (final_value - self.initial_capital) / self.initial_capital * 100

        result = {
            'initial_capital': self.initial_capital,
            'final_value': final_value,
            'total_return': total_return,
            'trade_records': self.trade_records,
            'daily_records': self.daily_records
        }

        logger.info(f"回测完成！初始资金: {self.initial_capital:,.2f}, 最终价值: {final_value:,.2f}, 总收益率: {total_return:.2f}%")

        return result


def parse_stock_signals(signals_text: str) -> List[Dict]:
    """
    解析股票信号文本

    Args:
        signals_text: 股票信号文本

    Returns:
        股票信号列表
    """
    signals = []
    lines = signals_text.strip().split('\n')

    for line in lines:
        parts = line.split()
        if len(parts) >= 3:
            date_str = parts[0].strip()
            code = parts[1].strip()
            name = parts[2].strip()

            try:
                date_obj = datetime.strptime(date_str, '%Y/%m/%d')
                formatted_date = date_obj.strftime('%Y%m%d')
                signals.append({
                    'date': formatted_date,
                    'code': code,
                    'name': name
                })
            except ValueError:
                logger.warning(f"无法解析日期: {date_str}")
                continue

    return signals


def main():
    """主函数"""
    signals_text = """
2025/12/12 300285 国瓷材料
2025/12/12 600930 华电新能
2025/12/12 688605 先锋精科
2025/12/12 600875 东方电气
2025/12/12 603063 禾望电气
2025/12/16 600733 北汽蓝谷
2025/12/16 002920 德赛西威
2025/12/17 302132 中航成飞
2025/12/17 600487 亨通光电
2025/12/18 300253 卫宁健康
2025/12/19 688150 莱特光电
2025/12/22 688627 精智达
2025/12/22 688668 鼎通科技
2025/12/23 600179 安通控股
2025/12/24 002245 蔚蓝锂芯
2025/12/24 300661 圣邦股份
2025/12/25 603733 仙鹤股份
2025/12/30 603662 柯力传感
2026/1/5 601808 中海油服
2026/1/6 300409 道氏技术
2026/1/6 603341 龙旗科技
2026/1/6 600273 嘉化能源
2026/1/6 600906 财达证券
2026/1/6 601568 北元集团
2026/1/6 300033 同花顺
2026/1/6 000768 中航西飞
2026/1/6 601211 国泰海通
2026/1/6 600206 有研新材
2026/1/6 000728 国元证券
2026/1/6 688065 凯赛生物
2026/1/6 300666 江丰电子
2026/1/6 601777 千里科技
2026/1/6 605599 菜百股份
2026/1/6 000686 东北证券
2026/1/6 601519 大智慧
2026/1/7 000983 山西焦煤
2026/1/7 601666 平煤股份
2026/1/7 601699 潞安环能
2026/1/7 600618 氯碱化工
2026/1/7 688503 聚和材料
2026/1/7 002092 中泰化学
2026/1/7 300054 鼎龙股份
2026/1/7 688765 禾元生物-U
2026/1/7 300224 正海磁材
2026/1/7 603568 伟明环保
2026/1/7 300398 飞凯材料
2026/1/7 300184 力源信息
2026/1/8 603588 高能环境
2026/1/8 300492 华图山鼎
2026/1/8 688777 中控技术
2026/1/8 688552 航天南湖
2026/1/8 002755 奥赛康
2026/1/8 603950 长源东谷
2026/1/9 301559 中集环科
2026/1/12 601949 中国出版
2026/1/12 600729 重庆百货
2026/1/12 002605 姚记科技
2026/1/12 002351 漫步者
2026/1/12 300182 捷成股份
2026/1/12 600452 涪陵电力
2026/1/12 300770 新媒股份
2026/1/12 601801 皖新传媒
2026/1/12 688153 唯捷创芯
2026/1/12 603112 华翔股份
2026/1/12 600373 中文传媒
2026/1/12 600821 金开新能
2026/1/12 688777 中控技术
2026/1/12 688208 道通科技
2026/1/12 300017 网宿科技
2026/1/13 600816 建元信托
2026/1/13 600415 小商品城
2026/1/13 002284 亚太股份
2026/1/13 688331 荣昌生物
2026/1/14 601216 君正集团
2026/1/14 600170 上海建工
2026/1/15 600763 通策医疗
2026/1/15 000401 金隅冀东
2026/1/15 301155 海力风电
2026/1/16 001270 ST*铖昌
2026/1/16 601668 中国能建
2026/1/16 600667 太极实业
2026/1/16 688403 汇成股份
2026/1/16 688719 国网信通
2026/1/20 688209 英集芯
2026/1/20 601117 中国化学
2026/1/21 002440 闰土股份
2026/1/21 600352 浙江龙盛
2026/1/22 300775 三角防务
2026/1/22 688390 固德威
2026/1/22 002815 崇达技术
2026/1/22 605111 新洁能
2026/1/23 600998 九州通
2026/1/23 601865 福莱特
2026/1/26 601390 中国中铁
2026/1/26 600761 安徽合力
2026/1/26 300294 博雅生物
2026/1/26 600161 天坛生物
2026/1/27 688206 三生国健
2026/1/27 301606 绿联科技
2026/1/27 301572 景津装备
2026/1/28 002867 周大生
2026/1/28 300570 太辰光
"""

    stock_signals = parse_stock_signals(signals_text)

    if not stock_signals:
        logger.error("未解析到任何股票信号")
        return 1

    logger.info(f"解析到 {len(stock_signals)} 条股票信号")

    tushare_token = os.getenv('TUSHARE_TOKEN', '')
    logger.info(f"使用 Tushare Token: {tushare_token[:10]}...{tushare_token[-10:]}")

    start_date = '20251201'
    end_date = '20260130'

    results = {}

    for strategy in ['M5', 'M10', 'M30', 'M60']:
        logger.info(f"\n{'='*60}")
        logger.info(f"开始运行 {strategy} 策略回测")
        logger.info(f"{'='*60}\n")

        backtester = StockBacktester(tushare_token=tushare_token, initial_capital=10000000.0)
        result = backtester.run_backtest(stock_signals, start_date, end_date, sell_strategy=strategy)

        if result:
            output_file = f'backtest_result_{strategy.lower()}.json'
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(result, f, ensure_ascii=False, indent=2)
            logger.info(f"回测结果已保存到 {output_file}")
            results[strategy] = result

            print("\n" + "="*60)
            print(f"{strategy} 策略回测结果摘要")
            print("="*60)
            print(f"初始资金: {result['initial_capital']:,.2f} 元")
            print(f"最终价值: {result['final_value']:,.2f} 元")
            print(f"总收益率: {result['total_return']:.2f}%")
            print(f"交易次数: {len(result['trade_records'])}")
            print("="*60 + "\n")

    if results:
        print("\n" + "="*60)
        print("策略对比")
        print("="*60)
        for strategy, result in results.items():
            print(f"{strategy}: 收益率 {result['total_return']:.2f}%, 交易次数 {len(result['trade_records'])}")
        print("="*60 + "\n")

    return 0


if __name__ == '__main__':
    sys.exit(main())
