#!/usr/bin/env python3
"""
生成股票回测HTML报告
"""
import json
import os
from typing import Dict, List
from datetime import datetime
import pandas as pd


class BacktestReportGenerator:
    """回测报告生成器"""

    def __init__(self, result: Dict):
        """
        初始化报告生成器

        Args:
            result: 回测结果字典
        """
        self.result = result

    def generate_html(self, output_file: str = 'backtest_report.html') -> None:
        """
        生成HTML报告

        Args:
            output_file: 输出文件路径
        """
        html_content = self._build_html()

        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(html_content)

        print(f"HTML报告已生成: {output_file}")

    def _build_html(self) -> str:
        """
        构建HTML内容

        Returns:
            HTML字符串
        """
        summary = self._get_summary()
        trade_table = self._get_trade_table()
        daily_table = self._get_daily_table()
        chart_data = self._get_chart_data()

        html = f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>股票回测报告</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}

        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            padding: 20px;
            min-height: 100vh;
        }}

        .container {{
            max-width: 1400px;
            margin: 0 auto;
            background: white;
            border-radius: 20px;
            box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
            padding: 40px;
        }}

        h1 {{
            color: #333;
            text-align: center;
            margin-bottom: 40px;
            font-size: 2.5em;
            font-weight: 700;
        }}

        .summary {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 40px;
        }}

        .summary-card {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 25px;
            border-radius: 15px;
            box-shadow: 0 10px 20px rgba(0, 0, 0, 0.1);
        }}

        .summary-card h3 {{
            font-size: 0.9em;
            margin-bottom: 10px;
            opacity: 0.9;
        }}

        .summary-card .value {{
            font-size: 2em;
            font-weight: 700;
        }}

        .summary-card .value.positive {{
            color: #4ade80;
        }}

        .summary-card .value.negative {{
            color: #f87171;
        }}

        .section {{
            margin-bottom: 40px;
        }}

        .section h2 {{
            color: #333;
            margin-bottom: 20px;
            font-size: 1.8em;
            border-bottom: 3px solid #667eea;
            padding-bottom: 10px;
        }}

        .chart-container {{
            background: #f8f9fa;
            padding: 30px;
            border-radius: 15px;
            margin-bottom: 40px;
            box-shadow: 0 5px 15px rgba(0, 0, 0, 0.05);
        }}

        table {{
            width: 100%;
            border-collapse: collapse;
            background: white;
            border-radius: 10px;
            overflow: hidden;
            box-shadow: 0 5px 15px rgba(0, 0, 0, 0.05);
        }}

        th {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 15px;
            text-align: left;
            font-weight: 600;
        }}

        td {{
            padding: 12px 15px;
            border-bottom: 1px solid #e5e7eb;
        }}

        tr:hover {{
            background: #f3f4f6;
        }}

        .action-buy {{
            color: #16a34a;
            font-weight: 600;
        }}

        .action-sell {{
            color: #dc2626;
            font-weight: 600;
        }}

        .profit-positive {{
            color: #16a34a;
            font-weight: 600;
        }}

        .profit-negative {{
            color: #dc2626;
            font-weight: 600;
        }}

        .tab-container {{
            margin-bottom: 40px;
        }}

        .tab-buttons {{
            display: flex;
            gap: 10px;
            margin-bottom: 20px;
        }}

        .tab-button {{
            padding: 12px 30px;
            background: #e5e7eb;
            border: none;
            border-radius: 10px;
            cursor: pointer;
            font-size: 1em;
            font-weight: 600;
            transition: all 0.3s ease;
        }}

        .tab-button.active {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
        }}

        .tab-button:hover {{
            transform: translateY(-2px);
            box-shadow: 0 5px 15px rgba(0, 0, 0, 0.2);
        }}

        .tab-content {{
            display: none;
        }}

        .tab-content.active {{
            display: block;
        }}

        .table-wrapper {{
            overflow-x: auto;
            max-height: 600px;
            overflow-y: auto;
        }}

        .footer {{
            text-align: center;
            margin-top: 40px;
            padding-top: 20px;
            border-top: 1px solid #e5e7eb;
            color: #6b7280;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>📊 股票回测报告</h1>

        <div class="summary">
            {summary}
        </div>

        <div class="section">
            <h2>📈 收益曲线</h2>
            <div class="chart-container">
                <canvas id="portfolioChart"></canvas>
            </div>
        </div>

        <div class="section">
            <h2>📋 交易记录</h2>
            <div class="tab-container">
                <div class="tab-buttons">
                    <button class="tab-button active" onclick="showTab('trades')">交易明细</button>
                    <button class="tab-button" onclick="showTab('daily')">每日记录</button>
                </div>

                <div id="trades" class="tab-content active">
                    <div class="table-wrapper">
                        {trade_table}
                    </div>
                </div>

                <div id="daily" class="tab-content">
                    <div class="table-wrapper">
                        {daily_table}
                    </div>
                </div>
            </div>
        </div>

        <div class="footer">
            <p>报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        </div>
    </div>

    <script>
        const chartData = {chart_data};

        const ctx = document.getElementById('portfolioChart').getContext('2d');
        new Chart(ctx, {{
            type: 'line',
            data: {{
                labels: chartData.labels,
                datasets: [{{
                    label: '总资产',
                    data: chartData.totalValue,
                    borderColor: 'rgb(102, 126, 234)',
                    backgroundColor: 'rgba(102, 126, 234, 0.1)',
                    fill: true,
                    tension: 0.4
                }}, {{
                    label: '现金',
                    data: chartData.cash,
                    borderColor: 'rgb(118, 75, 162)',
                    backgroundColor: 'rgba(118, 75, 162, 0.1)',
                    fill: true,
                    tension: 0.4
                }}]
            }},
            options: {{
                responsive: true,
                plugins: {{
                    title: {{
                        display: true,
                        text: '资产变化趋势'
                    }},
                    legend: {{
                        position: 'top'
                    }}
                }},
                scales: {{
                    y: {{
                        beginAtZero: false,
                        ticks: {{
                            callback: function(value) {{
                                return value.toLocaleString('zh-CN', {{
                                    style: 'currency',
                                    currency: 'CNY'
                                }});
                            }}
                        }}
                    }}
                }}
            }}
        }});

        function showTab(tabName) {{
            const tabs = document.querySelectorAll('.tab-content');
            const buttons = document.querySelectorAll('.tab-button');

            tabs.forEach(tab => tab.classList.remove('active'));
            buttons.forEach(button => button.classList.remove('active'));

            document.getElementById(tabName).classList.add('active');
            event.target.classList.add('active');
        }}
    </script>
</body>
</html>
"""
        return html


def _generate_trade_rows(trade_records: List[Dict]) -> str:
    """
    生成交易明细表格行

    Args:
        trade_records: 交易记录列表

    Returns:
        HTML表格行字符串
    """
    rows = []
    for record in trade_records:
        action = record.get('action', '')
        action_text = '买入' if action == 'buy' else '卖出'
        action_class = 'positive' if action == 'buy' else 'negative'
        
        profit = record.get('profit', 0)
        profit_text = f"{profit:,.2f}" if profit != 0 else '-'
        profit_class = 'positive' if profit > 0 else 'negative' if profit < 0 else ''
        
        rows.append(f"""
            <tr>
                <td>{record.get('date', '')}</td>
                <td>{record.get('ts_code', '')}</td>
                <td class="{action_class}">{action_text}</td>
                <td>{record.get('price', 0):.2f}</td>
                <td>{record.get('shares', 0):,}</td>
                <td>{record.get('amount', 0):,.2f}</td>
                <td class="{profit_class}">{profit_text}</td>
                <td>{record.get('reason', '')}</td>
            </tr>
        """)
    
    return ''.join(rows)


def _generate_daily_holdings_rows(daily_records: List[Dict]) -> str:
    """
    生成每日持仓表格行

    Args:
        daily_records: 每日记录列表

    Returns:
        HTML表格行字符串
    """
    rows = []
    for record in daily_records:
        positions = record.get('positions', [])
        positions_text = ', '.join(positions) if positions else '-'
        
        rows.append(f"""
            <tr>
                <td>{record.get('date', '')}</td>
                <td>{record.get('cash', 0):,.2f}</td>
                <td>{record.get('holdings_value', 0):,.2f}</td>
                <td>{record.get('total_value', 0):,.2f}</td>
                <td>{record.get('holdings_count', 0)}</td>
                <td>{positions_text}</td>
            </tr>
        """)
    
    return ''.join(rows)


    def _get_summary(self) -> str:
        """
        获取摘要卡片HTML

        Returns:
            摘要卡片HTML字符串
        """
        initial_capital = self.result['initial_capital']
        final_value = self.result['final_value']
        total_return = self.result['total_return']
        trade_count = len(self.result['trade_records'])

        profit = final_value - initial_capital
        return_class = 'positive' if profit >= 0 else 'negative'
        return_sign = '+' if profit >= 0 else ''

        return f"""
            <div class="summary-card">
                <h3>初始资金</h3>
                <div class="value">{initial_capital:,.2f} 元</div>
            </div>
            <div class="summary-card">
                <h3>最终价值</h3>
                <div class="value">{final_value:,.2f} 元</div>
            </div>
            <div class="summary-card">
                <h3>总收益</h3>
                <div class="value {return_class}">{return_sign}{profit:,.2f} 元</div>
            </div>
            <div class="summary-card">
                <h3>总收益率</h3>
                <div class="value {return_class}">{return_sign}{total_return:.2f}%</div>
            </div>
            <div class="summary-card">
                <h3>交易次数</h3>
                <div class="value">{trade_count}</div>
            </div>
        """

    def _get_trade_table(self) -> str:
        """
        获取交易记录表格HTML

        Returns:
            交易记录表格HTML字符串
        """
        trades = self.result['trade_records']

        if not trades:
            return '<p>暂无交易记录</p>'

        rows = []
        for trade in trades:
            action_class = 'action-buy' if trade['action'] == 'buy' else 'action-sell'
            action_text = '买入' if trade['action'] == 'buy' else '卖出'

            if 'profit' in trade:
                profit_class = 'profit-positive' if trade['profit'] >= 0 else 'profit-negative'
                profit_text = f"{trade['profit']:,.2f} ({trade['profit_ratio']:.2f}%)"
            else:
                profit_class = ''
                profit_text = '-'

            rows.append(f"""
                <tr>
                    <td>{trade['date']}</td>
                    <td>{trade['ts_code']}</td>
                    <td class="{action_class}">{action_text}</td>
                    <td>{trade['price']:.2f}</td>
                    <td>{trade['shares']:,}</td>
                    <td>{trade['amount']:,.2f}</td>
                    <td class="{profit_class}">{profit_text}</td>
                    <td>{trade['reason']}</td>
                    <td>{trade['cash_after']:,.2f}</td>
                    <td>{trade['holdings_count']}</td>
                </tr>
            """)

        return f"""
            <table>
                <thead>
                    <tr>
                        <th>日期</th>
                        <th>股票代码</th>
                        <th>操作</th>
                        <th>价格</th>
                        <th>数量</th>
                        <th>金额</th>
                        <th>盈亏</th>
                        <th>原因</th>
                        <th>剩余现金</th>
                        <th>持仓数</th>
                    </tr>
                </thead>
                <tbody>
                    {''.join(rows)}
                </tbody>
            </table>
        """

    def _get_daily_table(self) -> str:
        """
        获取每日记录表格HTML

        Returns:
            每日记录表格HTML字符串
        """
        daily_records = self.result['daily_records']

        if not daily_records:
            return '<p>暂无每日记录</p>'

        rows = []
        for record in daily_records:
            positions_text = ', '.join(record['positions']) if record['positions'] else '无持仓'
            rows.append(f"""
                <tr>
                    <td>{record['date']}</td>
                    <td>{record['cash']:,.2f}</td>
                    <td>{record['holdings_value']:,.2f}</td>
                    <td>{record['total_value']:,.2f}</td>
                    <td>{record['holdings_count']}</td>
                    <td>{positions_text}</td>
                </tr>
            """)

        return f"""
            <table>
                <thead>
                    <tr>
                        <th>日期</th>
                        <th>现金</th>
                        <th>持仓市值</th>
                        <th>总资产</th>
                        <th>持仓数</th>
                        <th>持仓股票</th>
                    </tr>
                </thead>
                <tbody>
                    {''.join(rows)}
                </tbody>
            </table>
        """

    def _get_chart_data(self) -> str:
        """
        获取图表数据JSON字符串

        Returns:
            图表数据JSON字符串
        """
        daily_records = self.result['daily_records']

        labels = [record['date'] for record in daily_records]
        total_value = [record['total_value'] for record in daily_records]
        cash = [record['cash'] for record in daily_records]

        data = {
            'labels': labels,
            'totalValue': total_value,
            'cash': cash
        }

        return json.dumps(data)


def main():
    """主函数"""
    strategies = ['M5', 'M10', 'M30', 'M60']
    result_files = {
        'M5': 'backtest_result_m5.json',
        'M10': 'backtest_result_m10.json',
        'M30': 'backtest_result_m30.json',
        'M60': 'backtest_result_m60.json'
    }

    results = {}
    for strategy in strategies:
        result_file = result_files[strategy]
        if not os.path.exists(result_file):
            print(f"警告: 找不到回测结果文件 {result_file}，跳过")
            continue

        with open(result_file, 'r', encoding='utf-8') as f:
            results[strategy] = json.load(f)

    if len(results) >= 2:
        generate_comparison_report(results, 'backtest_report.html')
        print(f"已生成合并报告: backtest_report.html")
    else:
        print(f"错误: 需要至少两个策略的结果文件，当前只有 {len(results)} 个")
        return 1

    return 0


def generate_comparison_report(results: Dict[str, Dict], output_file: str = 'backtest_comparison.html') -> None:
    """
    生成策略对比报告

    Args:
        results: 包含多个策略结果的字典
        output_file: 输出文件路径
    """
    comparison_data = {}
    for strategy, result in results.items():
        comparison_data[strategy] = {
            'initial_capital': result['initial_capital'],
            'final_value': result['final_value'],
            'total_return': result['total_return'],
            'trade_count': len(result['trade_records']),
            'trade_records': result['trade_records'],
            'daily_records': result['daily_records']
        }

    html_content = _build_comparison_html(comparison_data)

    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(html_content)

    print(f"已生成策略对比报告: {output_file}")


def _build_comparison_html(comparison_data: Dict) -> str:
    """
    构建对比报告HTML

    Args:
        comparison_data: 对比数据

    Returns:
        HTML字符串
    """
    strategies = list(comparison_data.keys())
    strategy_colors = {
        'M5': '#f5576c',
        'M10': '#00f2fe',
        'M30': '#4ade80',
        'M60': '#fbbf24'
    }
    
    first_strategy = strategies[0]
    dates = [record['date'] for record in comparison_data[first_strategy]['daily_records']]
    
    datasets_list = []
    for strategy in strategies:
        data = comparison_data[strategy]
        values = [record['total_value'] for record in data['daily_records']]
        color = strategy_colors.get(strategy, '#667eea')
        datasets_list.append(f"""{{
                        label: '{strategy} 策略',
                        data: {values},
                        borderColor: '{color}',
                        backgroundColor: '{color}20',
                        fill: true,
                        tension: 0.4,
                        pointRadius: 0,
                        pointHoverRadius: 6
                    }}""")
    
    datasets_str = ',\n                    '.join(datasets_list)
    
    summary_cards_html = ''
    for strategy in strategies:
        data = comparison_data[strategy]
        color = strategy_colors.get(strategy, '#667eea')
        winner_class = 'winner' if strategy == first_strategy else ''
        summary_cards_html += f"""
            <div class="card {strategy.lower()} {winner_class}">
                <h2>{strategy} 策略</h2>
                <div class="value">{data['total_return']:.2f}%</div>
                <div class="label">总收益率</div>
            </div>
            <div class="card">
                <h2>{strategy} 交易次数</h2>
                <div class="value">{data['trade_count']}</div>
                <div class="label">总交易次数</div>
            </div>
        """
    
    comparison_table_header = '<tr><th>指标</th>' + ''.join([f'<th>{strategy} 策略</th>' for strategy in strategies]) + '</tr>'
    
    comparison_table_rows = ''
    
    initial_capital_row = '<tr><td>初始资金</td>'
    for strategy in strategies:
        initial_capital_row += f'<td>{comparison_data[strategy]["initial_capital"]:,.2f} 元</td>'
    initial_capital_row += '</tr>'
    comparison_table_rows += initial_capital_row
    
    final_value_row = '<tr><td>最终价值</td>'
    for strategy in strategies:
        final_value_row += f'<td>{comparison_data[strategy]["final_value"]:,.2f} 元</td>'
    final_value_row += '</tr>'
    comparison_table_rows += final_value_row
    
    total_return_row = '<tr><td>总收益率</td>'
    for strategy in strategies:
        return_val = comparison_data[strategy]['total_return']
        color_class = 'positive' if return_val > 0 else 'negative'
        total_return_row += f'<td class="{color_class}">{return_val:.2f}%</td>'
    total_return_row += '</tr>'
    comparison_table_rows += total_return_row
    
    trade_count_row = '<tr><td>交易次数</td>'
    for strategy in strategies:
        trade_count_row += f'<td>{comparison_data[strategy]["trade_count"]}</td>'
    trade_count_row += '</tr>'
    comparison_table_rows += trade_count_row
    
    tabs_html = ''
    for i, strategy in enumerate(strategies):
        active_class = 'active' if i == 0 else ''
        tabs_html += f'<button class="tab {active_class}" onclick="switchTab(\'{strategy.lower()}\')">{strategy} 交易明细</button>\n'
    for i, strategy in enumerate(strategies):
        tabs_html += f'<button class="tab" onclick="switchTab(\'{strategy.lower()}-daily\')">{strategy} 每日持仓</button>\n'
    
    tab_contents_html = ''
    for i, strategy in enumerate(strategies):
        active_class = 'active' if i == 0 else ''
        tab_contents_html += f'''
        <div id="{strategy.lower()}-content" class="tab-content {active_class}">
            <div class="table-container">
                <table>
                    <thead>
                        <tr>
                            <th>日期</th>
                            <th>股票代码</th>
                            <th>操作</th>
                            <th>价格</th>
                            <th>数量</th>
                            <th>金额</th>
                            <th>盈亏</th>
                            <th>原因</th>
                        </tr>
                    </thead>
                    <tbody>
                        {_generate_trade_rows(comparison_data[strategy]['trade_records'])}
                    </tbody>
                </table>
            </div>
        </div>
        '''
    
    for i, strategy in enumerate(strategies):
        tab_contents_html += f'''
        <div id="{strategy.lower()}-daily-content" class="tab-content">
            <div class="table-container">
                <table>
                    <thead>
                        <tr>
                            <th>日期</th>
                            <th>现金</th>
                            <th>持仓市值</th>
                            <th>总资产</th>
                            <th>持仓数量</th>
                            <th>持仓股票</th>
                        </tr>
                    </thead>
                    <tbody>
                        {_generate_daily_holdings_rows(comparison_data[strategy]['daily_records'])}
                    </tbody>
                </table>
            </div>
        </div>
        '''
    
    subtitle = ' vs '.join(strategies) + ' 卖出策略性能对比'
    first_tab = strategies[0].lower()
    
    html = f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>股票回测策略对比报告</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}

        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            padding: 20px;
            min-height: 100vh;
        }}

        .container {{
            max-width: 1400px;
            margin: 0 auto;
            background: white;
            border-radius: 20px;
            box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
            padding: 40px;
        }}

        h1 {{
            text-align: center;
            color: #333;
            margin-bottom: 10px;
            font-size: 32px;
        }}

        .subtitle {{
            text-align: center;
            color: #666;
            margin-bottom: 30px;
            font-size: 14px;
        }}

        .summary-cards {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }}

        .card {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 25px;
            border-radius: 15px;
            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.2);
        }}

        .card h2 {{
            font-size: 18px;
            margin-bottom: 15px;
            opacity: 0.9;
        }}

        .card .value {{
            font-size: 36px;
            font-weight: bold;
            margin-bottom: 5px;
        }}

        .card .label {{
            font-size: 14px;
            opacity: 0.8;
        }}

        .card.m5 {{
            background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
        }}

        .card.m10 {{
            background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
        }}

        .card.m30 {{
            background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);
        }}

        .card.m60 {{
            background: linear-gradient(135deg, #fa709a 0%, #fee140 100%);
        }}

        .card.winner {{
            border: 3px solid #ffd700;
            box-shadow: 0 10px 30px rgba(255, 215, 0, 0.4);
        }}

        .chart-container {{
            background: #f8f9fa;
            padding: 30px;
            border-radius: 15px;
            margin-bottom: 30px;
            box-shadow: 0 5px 15px rgba(0, 0, 0, 0.1);
        }}

        .chart-container h3 {{
            color: #333;
            margin-bottom: 20px;
            font-size: 20px;
        }}

        table {{
            width: 100%;
            border-collapse: collapse;
            background: white;
            border-radius: 10px;
            overflow: hidden;
            box-shadow: 0 5px 15px rgba(0, 0, 0, 0.1);
            margin-bottom: 30px;
        }}

        th {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 15px;
            text-align: left;
            font-weight: 600;
        }}

        td {{
            padding: 15px;
            border-bottom: 1px solid #eee;
        }}

        tr:hover {{
            background: #f8f9fa;
        }}

        .positive {{
            color: #28a745;
            font-weight: bold;
        }}

        .negative {{
            color: #dc3545;
            font-weight: bold;
        }}

        .tabs {{
            display: flex;
            flex-wrap: wrap;
            margin-bottom: 20px;
            border-bottom: 2px solid #eee;
        }}

        .tab {{
            padding: 15px 30px;
            cursor: pointer;
            background: #f8f9fa;
            border: none;
            border-bottom: 3px solid transparent;
            font-size: 16px;
            font-weight: 600;
            color: #666;
            transition: all 0.3s;
        }}

        .tab:hover {{
            background: #e9ecef;
        }}

        .tab.active {{
            background: white;
            border-bottom: 3px solid #667eea;
            color: #667eea;
        }}

        .tab-content {{
            display: none;
        }}

        .tab-content.active {{
            display: block;
        }}

        .table-container {{
            max-height: 500px;
            overflow-y: auto;
        }}

        .table-container::-webkit-scrollbar {{
            width: 8px;
        }}

        .table-container::-webkit-scrollbar-track {{
            background: #f1f1f1;
            border-radius: 4px;
        }}

        .table-container::-webkit-scrollbar-thumb {{
            background: #888;
            border-radius: 4px;
        }}

        .table-container::-webkit-scrollbar-thumb:hover {{
            background: #555;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>📊 股票回测策略对比报告</h1>
        <p class="subtitle">{subtitle}</p>

        <div class="summary-cards">
            {summary_cards_html}
        </div>

        <div class="chart-container">
            <h3>📈 资产变化曲线对比</h3>
            <canvas id="chart"></canvas>
        </div>

        <table>
            <thead>
                {comparison_table_header}
            </thead>
            <tbody>
                {comparison_table_rows}
            </tbody>
        </table>

        <div class="tabs">
            {tabs_html}
        </div>

        {tab_contents_html}
    </div>

    <script>
        function switchTab(tabName) {{
            const tabs = document.querySelectorAll('.tab');
            const contents = document.querySelectorAll('.tab-content');
            
            tabs.forEach(tab => tab.classList.remove('active'));
            contents.forEach(content => content.classList.remove('active'));
            
            document.querySelector(`.tab[onclick="switchTab('${{tabName}}')"]`).classList.add('active');
            document.getElementById(`${{tabName}}-content`).classList.add('active');
        }}

        const ctx = document.getElementById('chart').getContext('2d');
        new Chart(ctx, {{
            type: 'line',
            data: {{
                labels: {dates},
                datasets: [
                    {datasets_str}
                ]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: true,
                aspectRatio: 2,
                plugins: {{
                    legend: {{
                        position: 'top',
                        labels: {{
                            font: {{
                                size: 14,
                                weight: 'bold'
                            }},
                            padding: 20
                        }}
                    }},
                    tooltip: {{
                        mode: 'index',
                        intersect: false,
                        backgroundColor: 'rgba(0, 0, 0, 0.8)',
                        titleFont: {{
                            size: 14,
                            weight: 'bold'
                        }},
                        bodyFont: {{
                            size: 12
                        }},
                        padding: 12,
                        cornerRadius: 8
                    }}
                }},
                scales: {{
                    x: {{
                        grid: {{
                            display: false
                        }},
                        ticks: {{
                            maxTicksLimit: 10
                        }}
                    }},
                    y: {{
                        beginAtZero: false,
                        grid: {{
                            color: 'rgba(0, 0, 0, 0.05)'
                        }},
                        ticks: {{
                            callback: function(value) {{
                                return (value / 1000000).toFixed(1) + 'M';
                            }}
                        }}
                    }}
                }},
                interaction: {{
                    mode: 'index',
                    intersect: false
                }}
            }}
        }});
    </script>
</body>
</html>
    """
    return html


if __name__ == '__main__':
    import sys
    sys.exit(main())
