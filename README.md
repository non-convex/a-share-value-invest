# A-Share Value Invest (`a-share-value-invest`)

一套专为 **中国A股市场（沪深京主板 / 创业板 / 科创板）** 打造的实战派基本面价值投资 AI Agent Skill。

不同于照搬美股教科书的通用财务模板，本技能针对A股**“合并报表两张皮、政策与集采强干预、散户与量化趋势资金博弈剧烈、部分民企治理暗雷多”**的真实生态，提炼出一套经过实战验证的 **“五步漏斗 + 两大跟踪推演模块”** 研究方法论。

---

## 核心方法论架构

```text
第一步：5分钟排雷体检 (veto)
  └─ 严查五条红线：存贷双高 / 净现比背离 / 高质押减持 / 铁公鸡圈钱 / 商誉与应收暗雷

第二步：撕开“两张皮”讲透生意模式 (business & explain)
  └─ 穿透核心利润子公司 · 大白话拆解上下游占款(5-7年比例验证) · 真假护城河压力测试与打分

第三步：跨越周期的深度财务体检 (financials)
  └─ 5-7年跨周期全景表 · 杜邦穿透表观ROE · 核算真实自由现金流(FCF = OCF - CapEx)

第四步：管理层“翻旧账”与股东回报检验 (governance)
  └─ 审计3-5年前年报战略目标兑现度 · 检验收获期分红率跃升与注销式回购诚意

第五步：SOTP分部估值、对手盘思维与三年赔率拍板 (valuation)
  └─ 保守合理估值 vs 悲观底线估值 · 剖析空头逻辑防价值陷阱 · 3年CAGR与上下行赔率验算

专项模块 A：零噪声一手增量追踪 (update)
  └─ 剔除股吧水文，仅提炼交易所公告(校验准确编号)、监管/医保批件、机构调研纪要核心增量

专项模块 B：长周期周K复盘与三阶段推演 (kline)
  └─ 5-7年周K箱体铁底/铁顶归因 · 财报排雷窗口博弈心理 · 未来三阶段剧本与破顶唯一胜负手
```

---

## 仓库目录结构

```text
a-share-value-invest/
├── SKILL.md                                  # 核心技能定义、任务路由与A股四大底层铁律
├── README.md
├── LICENSE
├── .gitignore
├── agents/
│   └── openai.yaml                           # Codex / OpenAI Agent 界面元数据
├── references/
│   ├── step1-2-veto-and-business.md          # 第1-2步：五条红线排雷细则、报表两张皮拆解与白话穿透法
│   ├── step3-5-financials-and-sotp.md        # 第3-5步：跨周期FCF体检、翻旧账审计与SOTP赔率决策法
│   ├── module-update-and-kline.md            # 专项模块：一手公告去噪协议 & 长周期周K箱体复盘推演
│   └── a-share-industry-playbooks.md         # 医药、消费、高端制造、强周期、高股息五大行业估值速查表
├── examples/
│   └── huadong-medicine-000963.md            # 黄金标杆案例：华东医药(000963.SZ)全流程完整示范
└── scripts/
    └── valuation_calc.py                     # 零依赖 Python3 核算器（FCF占款 / SOTP汇总 / 三年赔率）
```

---

## 安装方式

本仓库采用通用 Agent Skills 标准根目录结构，兼容主流 AI 编程与研究助手：

### 1. 使用 `skills` CLI 一键安装（推荐）
```bash
npx skills add non-convex/a-share-value-invest
```

### 2. 直接克隆到各客户端技能目录

- **Antigravity**:
  ```bash
  git clone https://github.com/non-convex/a-share-value-invest.git ~/.gemini/config/skills/a-share-value-invest
  ```
- **Codex / 通用 `.agents` 目录**:
  ```bash
  git clone https://github.com/non-convex/a-share-value-invest.git ~/.agents/skills/a-share-value-invest
  ```
- **Claude Code**:
  ```bash
  git clone https://github.com/non-convex/a-share-value-invest.git ~/.claude/skills/a-share-value-invest
  ```

---

## 常用提问触发示例

安装后，你可以按渐进式节奏或指定模块让 AI 协助研究任意 A 股公司：

1. **渐进式初筛（强烈推荐新标的）**
   > “我想研究【贵州茅台 / 德赛西威 / 某A股】，你先按价值投资框架做第一步排雷和第二步生意模式研究，第二步要给我彻底讲清楚。”
2. **接续完成深度估值与买点拍板**
   > “直接结合第三、四、五步，用分部估值法算算现在值不值得买。”
3. **会计科目大白话穿透**
   > “财报里押占了这么多应收账款/合同负债是什么意思？过去5到7年也是这样吗？”
4. **日常持仓去噪跟踪**
   > “这只票自我们上次聊（或自2026年三季报）到现在有什么增量信息吗？不要市场噪声，只要真正核心的公告、临床/订单事件和调研材料。”
5. **长周期周K复盘与未来走势推演**
   > *（附上一张前复权周K截图）* “这是它的周K图，关注2020年之后的走势，大的趋势上可以分为哪几个阶段？结合资料给出每个阶段涨跌的原因，并推演未来走势会如何。”

---

## 辅助核算脚本 (`valuation_calc.py`)

技能内置零第三方依赖的 Python 3 命令行工具，供 AI 在执行第2、3、5步时进行精确算术验算（避免大模型心算复合收益率与分部加总误差）：

```bash
# 1. 核算净现比、真实自由现金流(FCF)与上下游净占款
python3 scripts/valuation_calc.py fcf \
  --net-profit 34.14 --ocf 42.46 --capex 10.42 \
  --ar 89.86 --ap 50.60 --revenue 436.12 --dividend-total 16.31

# 2. SOTP 分部估值汇总（保守合理估值 vs 悲观底线估值）
python3 scripts/valuation_calc.py sotp \
  --shares 17.54 --price 26.0 \
  --segment "医药商业:35:30:8-10x PE" \
  --segment "医药工业-老药底座:380:340:12-14x PE" \
  --segment "医药工业-创新药:120:70:3.5x PS" \
  --segment "医美+工业微生物:40:15:周期底部折价"

# 3. 测算三年期目标市值、含分红年化复合收益率(CAGR)与上下行赔率
python3 scripts/valuation_calc.py odds \
  --price 26.0 --shares 17.54 --base-profit 34.14 \
  --growth-low 0.08 --growth-high 0.10 \
  --pe-low 16 --pe-high 18 --dps 0.93 --floor-pe 11.0
```

---

## 免责声明

本技能及示例仅供企业基本面研究与财务分析方法论交流，不构成任何证券投资建议。股市有风险，投资需独立决策并自担风险。
