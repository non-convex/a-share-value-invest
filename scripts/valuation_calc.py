#!/usr/bin/env python3
"""
A-Share Value Investing Calculator (Zero-dependency Python 3 CLI)

Provides deterministic arithmetic for Step 2, Step 3, and Step 5 of the
a-share-value-invest workflow so the agent never makes mental-math errors on:
  1. fcf   : Net working capital occupation, net-to-cash ratio, and true Free Cash Flow
  2. sotp  : Sum-of-the-Parts valuation (Conservative Fair Value vs. Pessimistic Floor)
  3. odds  : 3-Year target market cap, share price, CAGR (with dividends), and Up/Down odds ratio

Usage examples:
  python3 valuation_calc.py fcf --net-profit 34.14 --ocf 42.46 --capex 10.42 \
      --ar 89.86 --prepay 5.10 --ap 50.60 --contract-liab 3.20 --revenue 436.12

  python3 valuation_calc.py sotp --shares 17.54 --price 26.0 \
      --segment "医药商业:35:30:8-10x PE" \
      --segment "医药工业-老药底座:380:340:12-14x PE" \
      --segment "医药工业-创新药:120:70:3.5x PS" \
      --segment "医美+工业微生物:40:15:周期底部折价"

  python3 valuation_calc.py odds --price 26.0 --shares 17.54 --base-profit 34.14 \
      --growth-low 0.08 --growth-high 0.10 --pe-low 16 --pe-high 18 \
      --dps 0.93 --floor-pe 11.0
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import List, Tuple


def parse_segment(raw: str) -> Tuple[str, float, float, str]:
    """Parse 'Name:ConservativeVal:FloorVal[:Note]' into structured tuple."""
    parts = raw.split(":", 3)
    if len(parts) < 3:
        raise ValueError(
            f"Invalid --segment '{raw}'. Expected '名称:保守估值(亿):悲观估值(亿)[:估值逻辑]'."
        )
    name = parts[0].strip()
    cons = float(parts[1])
    floor = float(parts[2])
    note = parts[3].strip() if len(parts) == 4 else ""
    return name, cons, floor, note


def cmd_fcf(args: argparse.Namespace) -> int:
    true_fcf = args.ocf - args.capex
    net_cash_ratio = args.ocf / args.net_profit if args.net_profit != 0 else float("nan")
    fcf_conversion = true_fcf / args.net_profit if args.net_profit != 0 else float("nan")

    upstream_float = args.ap + args.notes_payable + args.contract_liab
    downstream_tied = args.ar + args.notes_receivable + args.prepay
    net_wc_occupation = upstream_float - downstream_tied

    result = {
        "net_profit_bn": round(args.net_profit, 2),
        "operating_cash_flow_bn": round(args.ocf, 2),
        "capex_bn": round(args.capex, 2),
        "true_fcf_bn": round(true_fcf, 2),
        "net_to_cash_ratio": round(net_cash_ratio, 3),
        "fcf_to_net_profit_ratio": round(fcf_conversion, 3),
        "upstream_occupied_bn": round(upstream_float, 2),
        "downstream_tied_up_bn": round(downstream_tied, 2),
        "net_bargaining_float_bn": round(net_wc_occupation, 2),
    }
    if args.revenue and args.revenue > 0:
        result["ar_to_revenue_pct"] = round((args.ar / args.revenue) * 100, 2)
        result["ar_turnover_months"] = round((args.ar / args.revenue) * 12, 2)
    if args.dividend_total is not None:
        result["dividend_total_bn"] = round(args.dividend_total, 2)
        result["payout_ratio_pct"] = (
            round((args.dividend_total / args.net_profit) * 100, 2)
            if args.net_profit > 0
            else None
        )
        result["fcf_surplus_after_dividend_bn"] = round(true_fcf - args.dividend_total, 2)

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    print("### 现金流与上下游占款核算结果")
    print(f"- **净现比 (经营现金流 / 归母净利)**: `{result['net_to_cash_ratio']:.2f}` ({args.ocf:.2f}亿 / {args.net_profit:.2f}亿)")
    print(f"- **真实自由现金流 (FCF = OCF - CapEx)**: **`{result['true_fcf_bn']:.2f} 亿元`** ({args.ocf:.2f}亿 - {args.capex:.2f}亿，FCF/净利 = `{result['fcf_to_net_profit_ratio']:.2f}`)")
    if "fcf_surplus_after_dividend_bn" in result:
        print(
            f"- **分红覆盖力**: 分红总额 `{result['dividend_total_bn']:.2f}亿` (分红率 `{result['payout_ratio_pct']:.1f}%`)，"
            f"派息后仍剩余自由现金 **`{result['fcf_surplus_after_dividend_bn']:.2f} 亿元`**"
        )
    print(
        f"- **上下游净占款 `(应付+合同负债) - (应收+预付)`**: **`{result['net_bargaining_float_bn']:+.2f} 亿元`** "
        f"(无偿占上游 `{upstream_float:.2f}亿` vs 被下游押占 `{downstream_tied:.2f}亿`)"
    )
    if "ar_to_revenue_pct" in result:
        print(
            f"- **应收账款占总营收比例**: `{result['ar_to_revenue_pct']:.1f}%` "
            f"(相当于压了约 `{result['ar_turnover_months']:.1f}` 个月总营收)"
        )
    return 0


def cmd_sotp(args: argparse.Namespace) -> int:
    segments = [parse_segment(s) for s in args.segment]
    total_cons = sum(x[1] for x in segments) + args.net_cash_adj
    total_floor = sum(x[2] for x in segments) + args.net_cash_adj
    current_mcap = args.shares * args.price
    cons_price = total_cons / args.shares
    floor_price = total_floor / args.shares
    upside_cons_pct = ((total_cons / current_mcap) - 1.0) * 100
    vs_floor_pct = ((total_floor / current_mcap) - 1.0) * 100

    result = {
        "current_price": round(args.price, 2),
        "shares_bn": round(args.shares, 4),
        "current_market_cap_bn": round(current_mcap, 2),
        "net_cash_adjustment_bn": round(args.net_cash_adj, 2),
        "segments": [
            {
                "name": name,
                "conservative_bn": cons,
                "pessimistic_floor_bn": floor,
                "note": note,
            }
            for name, cons, floor, note in segments
        ],
        "total_conservative_bn": round(total_cons, 2),
        "implied_conservative_price": round(cons_price, 2),
        "conservative_upside_pct": round(upside_cons_pct, 2),
        "total_pessimistic_floor_bn": round(total_floor, 2),
        "implied_floor_price": round(floor_price, 2),
        "floor_vs_current_pct": round(vs_floor_pct, 2),
    }

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    print("### SOTP 分部估值核算表")
    print(f"- **当前盘面**: 股价 `{args.price:.2f} 元` × 总股本 `{args.shares:.2f} 亿股` = 总市值 **`{current_mcap:.2f} 亿元`**\n")
    print("| 业务分部 | 估值方法与锚点 | 保守合理估值（亿元） | 悲观底线估值（亿元） |")
    print("| :--- | :--- | :---: | :---: |")
    for name, cons, floor, note in segments:
        print(f"| **{name}** | {note or '—'} | {cons:.1f} | {floor:.1f} |")
    if abs(args.net_cash_adj) > 1e-6:
        print(f"| **净现金/(净负债)调整** | 账面超额净现金或有息负债调整 | {args.net_cash_adj:+.1f} | {args.net_cash_adj:+.1f} |")
    print(
        f"| **合计总估值** | — | **`{total_cons:.1f} 亿元`** (`{cons_price:.2f}元/股`, `{upside_cons_pct:+.1f}%`) "
        f"| **`{total_floor:.1f} 亿元`** (`{floor_price:.2f}元/股`, `{vs_floor_pct:+.1f}%`) |"
    )
    return 0


def cmd_odds(args: argparse.Namespace) -> int:
    years = args.years
    current_mcap = args.price * args.shares
    current_pe = current_mcap / args.base_profit
    div_yield_annual = (args.dps / args.price) if args.price > 0 else 0.0
    cum_div_per_share = args.dps * years
    cum_div_return_pct = div_yield_annual * years * 100

    # Conservative low & high 3Y profit
    profit_low = args.base_profit * ((1.0 + args.growth_low) ** years)
    profit_high = args.base_profit * ((1.0 + args.growth_high) ** years)

    mcap_low = profit_low * args.pe_low
    mcap_high = profit_high * args.pe_high

    price_low = mcap_low / args.shares
    price_high = mcap_high / args.shares

    # Total return including cumulative cash dividends
    total_value_low = price_low + cum_div_per_share
    total_value_high = price_high + cum_div_per_share

    total_ret_low = (total_value_low / args.price) - 1.0
    total_ret_high = (total_value_high / args.price) - 1.0

    cagr_low = ((total_value_low / args.price) ** (1.0 / years)) - 1.0
    cagr_high = ((total_value_high / args.price) ** (1.0 / years)) - 1.0

    # Downside floor calculation
    floor_profit = args.floor_profit if args.floor_profit is not None else args.base_profit
    floor_mcap = floor_profit * args.floor_pe
    floor_price = floor_mcap / args.shares
    # Price-only drawdown vs dividend-cushioned 1Y drawdown
    raw_downside = min(0.0, (floor_price / args.price) - 1.0)
    downside_abs = abs(raw_downside)
    mid_upside = (total_ret_low + total_ret_high) / 2.0
    odds_ratio = (mid_upside / downside_abs) if downside_abs > 1e-4 else float("inf")

    result = {
        "years": years,
        "current_price": round(args.price, 2),
        "current_market_cap_bn": round(current_mcap, 2),
        "current_pe": round(current_pe, 2),
        "annual_dividend_yield_pct": round(div_yield_annual * 100, 2),
        "target_profit_range_bn": [round(profit_low, 2), round(profit_high, 2)],
        "target_mcap_range_bn": [round(mcap_low, 2), round(mcap_high, 2)],
        "target_price_range": [round(price_low, 2), round(price_high, 2)],
        "cumulative_dividend_return_pct": round(cum_div_return_pct, 2),
        "total_return_range_pct": [round(total_ret_low * 100, 2), round(total_ret_high * 100, 2)],
        "annualized_cagr_range_pct": [round(cagr_low * 100, 2), round(cagr_high * 100, 2)],
        "bear_floor_price": round(floor_price, 2),
        "max_downside_pct": round(raw_downside * 100, 2),
        "up_down_odds_ratio": round(odds_ratio, 2) if odds_ratio != float("inf") else "INF",
    }

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    print(f"### {years}年期收益与赔率测算结果")
    print(
        f"- **当前坐标**: 股价 `{args.price:.2f}元`，总市值 `{current_mcap:.1f}亿`，"
        f"对应基准PE `{current_pe:.1f}x`，当前股息率 **`{div_yield_annual*100:.2f}%`**"
    )
    print(
        f"- **{years}年后保守净利润区间**: `{profit_low:.2f}亿 ~ {profit_high:.2f}亿元` "
        f"(按年化 `{args.growth_low*100:.1f}% ~ {args.growth_high*100:.1f}%` 复合增长)"
    )
    print(
        f"- **{years}年后合理市值与目标价**: 给 `{args.pe_low:.1f}x ~ {args.pe_high:.1f}x PE` → "
        f"市值 **`{mcap_low:.0f}亿 ~ {mcap_high:.0f}亿元`**，对应股价 **`{price_low:.1f}元 ~ {price_high:.1f}元`**"
    )
    print(
        f"- **预期总回报 (含{years}年累计分红约`{cum_div_return_pct:.1f}%`)**: "
        f"**`{total_ret_low*100:.1f}% ~ {total_ret_high*100:.1f}%`** "
        f"(折合年化复合收益率 CAGR **`{cagr_low*100:.1f}% ~ {cagr_high*100:.1f}%`**)"
    )
    odds_str = f"{odds_ratio:.1f} : 1" if odds_ratio != float("inf") else "极高（现价低于熊市底线）"
    print(
        f"- **下行风险与赔率**: 极端熊市按 `{args.floor_pe:.1f}x PE` 计对应 `{floor_price:.2f}元` "
        f"(最大潜在空间回撤 `{raw_downside*100:.1f}%`)，中枢上下行赔率约为 **`{odds_str}`**"
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="A股价值投资五步法辅助计算器（FCF占款 / SOTP分部估值 / 三年赔率测算）"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_fcf = sub.add_parser("fcf", help="核算净现比、真实自由现金流(FCF)与上下游净占款")
    p_fcf.add_argument("--net-profit", type=float, required=True, help="归母净利润（亿元）")
    p_fcf.add_argument("--ocf", type=float, required=True, help="经营活动现金流净额（亿元）")
    p_fcf.add_argument("--capex", type=float, required=True, help="资本开支：购建固定资产无形资产等支付的现金（亿元）")
    p_fcf.add_argument("--ar", type=float, default=0.0, help="应收账款净额（亿元）")
    p_fcf.add_argument("--notes-receivable", type=float, default=0.0, help="应收票据及应收款项融资（亿元）")
    p_fcf.add_argument("--prepay", type=float, default=0.0, help="预付款项（亿元）")
    p_fcf.add_argument("--ap", type=float, default=0.0, help="应付账款（亿元）")
    p_fcf.add_argument("--notes-payable", type=float, default=0.0, help="应付票据（亿元）")
    p_fcf.add_argument("--contract-liab", type=float, default=0.0, help="合同负债/预收款项（亿元）")
    p_fcf.add_argument("--revenue", type=float, default=None, help="全年营业总收入（亿元，用于计算应收占收比）")
    p_fcf.add_argument("--dividend-total", type=float, default=None, help="全年现金分红总额（亿元）")
    p_fcf.add_argument("--json", action="store_true", help="输出JSON格式")
    p_fcf.set_defaults(func=cmd_fcf)

    p_sotp = sub.add_parser("sotp", help="SOTP分部估值汇总（保守合理估值 vs 悲观底线估值）")
    p_sotp.add_argument("--shares", type=float, required=True, help="总股本（亿股）")
    p_sotp.add_argument("--price", type=float, required=True, help="当前每股价格（元）")
    p_sotp.add_argument(
        "--segment",
        action="append",
        required=True,
        help="分部格式 '板块名:保守估值(亿):悲观底线估值(亿)[:估值依据]'，可重复传入多个",
    )
    p_sotp.add_argument("--net-cash-adj", type=float, default=0.0, help="超额净现金或净负债调整项（亿元，默认0）")
    p_sotp.add_argument("--json", action="store_true", help="输出JSON格式")
    p_sotp.set_defaults(func=cmd_sotp)

    p_odds = sub.add_parser("odds", help="测算三年期目标市值、含息年化复合收益率(CAGR)与赔率")
    p_odds.add_argument("--price", type=float, required=True, help="当前股价（元）")
    p_odds.add_argument("--shares", type=float, required=True, help="总股本（亿股）")
    p_odds.add_argument("--base-profit", type=float, required=True, help="当前/基准归母净利润（亿元）")
    p_odds.add_argument("--growth-low", type=float, required=True, help="保守年化利润增速下限（小数，如0.08表示8%%）")
    p_odds.add_argument("--growth-high", type=float, required=True, help="保守年化利润增速上限（小数，如0.10表示10%%）")
    p_odds.add_argument("--pe-low", type=float, required=True, help="目标合理修复PE下限")
    p_odds.add_argument("--pe-high", type=float, required=True, help="目标合理修复PE上限")
    p_odds.add_argument("--dps", type=float, default=0.0, help="预计每股年度现金分红（元/股）")
    p_odds.add_argument("--floor-pe", type=float, required=True, help="极端熊市底线PE倍数")
    p_odds.add_argument("--floor-profit", type=float, default=None, help="极端熊市底线净利润（亿元，默认等于base-profit）")
    p_odds.add_argument("--years", type=int, default=3, help="测算年限（默认3年）")
    p_odds.add_argument("--json", action="store_true", help="输出JSON格式")
    p_odds.set_defaults(func=cmd_odds)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
