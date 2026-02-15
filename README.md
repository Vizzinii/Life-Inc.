# 人生上市有限公司（Life_Inc）

该项目将个人财务视作“上市公司”，自动生成三大表、监管预警、研报摘要，并提供 Streamlit 实时可视化页面。

## 功能概览
- 账单导入与科目映射
- 会计分录与试算平衡
- 资产负债表 / 利润表 / 现金流量表
- 合规预警与研报生成
- Streamlit 多页面可视化

## 执行步骤
1. 安装 Python 3.11+（已验证 3.11.2）
2. 安装依赖

```bash
pip install streamlit
```

3. 启动可视化

```bash
streamlit run streamlit_app.py
```

## 新手使用指南
- 第一次使用可不上传文件，系统会自动加载样例数据
- 上传 CSV 后，先在左侧选择时间范围，再查看各个页面的结果
- 可在侧边栏“手动新增流水”补录数据，四个表会同步更新
- 看不懂专业指标时先关注“营业收入(revenue)、净利润(net_income)、负债率(debt_ratio)、研发强度(r_and_d_intensity)”四个核心卡片
- 想要一个“自定义评分”，在自定义指标页选择指标与权重并保存配置
- 配置会保存在 custom_indicator_configs.json，便于下次复用
- 模板可通过“导入/导出 JSON”进行迁移与共享

## 页面说明
- 首页：经营概览、监管提示、研报摘要
- 三大表：资产负债表 / 利润表 / 现金流量表 / 交易流水
- 趋势与K线：多周期K线、交易量、MACD 组合图与叠加对比
- 自定义指标：基于权重的综合评分与配置保存/导入/导出

## CSV 格式示例
支持任意列顺序，常见字段如下：
- 日期 / 交易日期 / date
- 金额 / 收支金额 / amount
- 类别 / 分类 / category
- 对方 / 交易对方 / counterparty
- 币种 / currency

示例：

```csv
日期,金额,类别,对方,币种
2026-01-05,12000,工资,公司,CNY
2026-01-10,1200,餐饮,餐厅,CNY
```

## 代码结构
- life_inc/ingest：账单解析与字段归一化
- life_inc/accounting：会计分录与试算平衡
- life_inc/statements：三大表生成
- life_inc/compliance：合规预警
- life_inc/research：研报生成
- life_inc/market：趋势与K线
- life_inc/presentation：报表与可视化支撑

## 本地验证
如需快速检查语法，可执行：

```bash
python -m compileall life_inc
```
