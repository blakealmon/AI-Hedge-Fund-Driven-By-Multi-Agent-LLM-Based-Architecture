#!/usr/bin/env python3
"""
Test script for debate optimization.

This script compares the original debate structure with the optimized version
to validate that quality is maintained while costs are reduced.
"""

import sys
from pathlib import Path
import time
import json

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from tradingagents.graph.trading_graph import TradingAgentsGraph
from tradingagents.default_config import DEFAULT_CONFIG


def estimate_llm_calls(config, has_unified_risk=False):
    """
    Estimate number of LLM calls based on configuration.
    
    Args:
        config: Configuration dictionary
        has_unified_risk: Whether using unified risk analyst
    
    Returns:
        dict with call counts
    """
    debate_rounds = config.get("max_debate_rounds", 0)
    risk_rounds = config.get("max_risk_discuss_rounds", 0)
    
    # Analyst calls (assume 4 analysts)
    analyst_calls = 4
    
    # Investment research calls
    research_calls = 2  # Bull + Bear
    if debate_rounds > 0:
        research_calls += 4 * debate_rounds  # Ask/Ans cycles
    research_calls += 1  # Research Manager
    
    # Risk analysis calls
    if has_unified_risk:
        risk_calls = 1  # Unified analyst only
    else:
        risk_calls = 3  # Risky + Safe + Neutral
        if risk_rounds > 0:
            risk_calls += 4 * risk_rounds  # Ask/Ans cycles
    risk_calls += 1  # Risk Judge
    
    # Other calls
    trader_calls = 1
    optimizer_calls = 1
    
    total = analyst_calls + research_calls + risk_calls + trader_calls + optimizer_calls
    
    return {
        "analysts": analyst_calls,
        "investment_research": research_calls,
        "risk_analysis": risk_calls,
        "trader": trader_calls,
        "optimizer": optimizer_calls,
        "total": total,
    }


def test_single_stock(ticker, date, mode="optimized"):
    """
    Test analysis for a single stock.
    
    Args:
        ticker: Stock ticker
        date: Analysis date
        mode: "original" or "optimized"
    
    Returns:
        dict with results
    """
    print(f"\n{'='*60}")
    print(f"Testing {ticker} - {mode.upper()} mode")
    print(f"{'='*60}")
    
    if mode == "original":
        # Original configuration with full debate
        config = DEFAULT_CONFIG.copy()
        config["max_debate_rounds"] = 1
        config["max_risk_discuss_rounds"] = 1
        has_unified = False
    else:
        # Optimized configuration with simplified debate
        config = DEFAULT_CONFIG.copy()
        config["max_debate_rounds"] = 0
        config["max_risk_discuss_rounds"] = 0
        has_unified = True  # When you implement it
    
    # Estimate calls
    estimates = estimate_llm_calls(config, has_unified)
    
    print(f"\nEstimated LLM calls:")
    print(f"  Analysts: {estimates['analysts']}")
    print(f"  Investment Research: {estimates['investment_research']}")
    print(f"  Risk Analysis: {estimates['risk_analysis']}")
    print(f"  Trader: {estimates['trader']}")
    print(f"  Optimizer: {estimates['optimizer']}")
    print(f"  TOTAL: {estimates['total']}")
    
    # Run analysis
    ta = TradingAgentsGraph(config=config, debug=False)
    
    start_time = time.time()
    final_state, decision = ta.propagate(ticker, date)
    elapsed = time.time() - start_time
    
    print(f"\nDecision: {decision}")
    print(f"Execution time: {elapsed:.2f}s")
    
    return {
        "ticker": ticker,
        "date": date,
        "mode": mode,
        "decision": decision,
        "elapsed_seconds": elapsed,
        "estimated_calls": estimates,
    }


def compare_modes(ticker, date):
    """
    Compare original vs optimized mode for the same stock.
    
    Args:
        ticker: Stock ticker
        date: Analysis date
    
    Returns:
        dict with comparison results
    """
    print(f"\n{'='*60}")
    print(f"COMPARISON TEST: {ticker} on {date}")
    print(f"{'='*60}")
    
    # Run both modes
    original = test_single_stock(ticker, date, mode="original")
    optimized = test_single_stock(ticker, date, mode="optimized")
    
    # Compare results
    decision_match = original["decision"] == optimized["decision"]
    calls_saved = original["estimated_calls"]["total"] - optimized["estimated_calls"]["total"]
    time_saved = original["elapsed_seconds"] - optimized["elapsed_seconds"]
    calls_reduction = (calls_saved / original["estimated_calls"]["total"]) * 100
    time_reduction = (time_saved / original["elapsed_seconds"]) * 100
    
    print(f"\n{'='*60}")
    print(f"COMPARISON SUMMARY")
    print(f"{'='*60}")
    print(f"\nDecisions:")
    print(f"  Original:  {original['decision']}")
    print(f"  Optimized: {optimized['decision']}")
    print(f"  Match: {'✓ YES' if decision_match else '✗ NO'}")
    
    print(f"\nLLM Calls:")
    print(f"  Original:  {original['estimated_calls']['total']} calls")
    print(f"  Optimized: {optimized['estimated_calls']['total']} calls")
    print(f"  Saved: {calls_saved} calls ({calls_reduction:.1f}% reduction)")
    
    print(f"\nExecution Time:")
    print(f"  Original:  {original['elapsed_seconds']:.2f}s")
    print(f"  Optimized: {optimized['elapsed_seconds']:.2f}s")
    print(f"  Saved: {time_saved:.2f}s ({time_reduction:.1f}% reduction)")
    
    # Detailed breakdown
    print(f"\nDetailed Call Breakdown:")
    print(f"{'Component':<25} {'Original':<12} {'Optimized':<12} {'Savings'}")
    print("-" * 60)
    
    for component in ["analysts", "investment_research", "risk_analysis", "trader", "optimizer"]:
        orig_count = original['estimated_calls'][component]
        opt_count = optimized['estimated_calls'][component]
        saved = orig_count - opt_count
        
        print(f"{component.replace('_', ' ').title():<25} {orig_count:<12} {opt_count:<12} {saved}")
    
    print("-" * 60)
    print(f"{'TOTAL':<25} "
          f"{original['estimated_calls']['total']:<12} "
          f"{optimized['estimated_calls']['total']:<12} "
          f"{calls_saved}")
    
    return {
        "ticker": ticker,
        "date": date,
        "original": original,
        "optimized": optimized,
        "decision_match": decision_match,
        "calls_saved": calls_saved,
        "calls_reduction_pct": calls_reduction,
        "time_saved": time_saved,
        "time_reduction_pct": time_reduction,
    }


def batch_comparison(tickers, date):
    """
    Run comparison across multiple stocks.
    
    Args:
        tickers: List of stock tickers
        date: Analysis date
    
    Returns:
        dict with aggregated results
    """
    print(f"\n{'='*80}")
    print(f"BATCH COMPARISON: {len(tickers)} stocks on {date}")
    print(f"{'='*80}")
    
    results = []
    for i, ticker in enumerate(tickers, 1):
        print(f"\n[{i}/{len(tickers)}] Processing {ticker}...")
        try:
            result = compare_modes(ticker, date)
            results.append(result)
        except Exception as e:
            print(f"Error processing {ticker}: {e}")
            continue
    
    # Aggregate statistics
    if not results:
        print("No results to aggregate")
        return
    
    total_stocks = len(results)
    decisions_match = sum(1 for r in results if r["decision_match"])
    agreement_rate = (decisions_match / total_stocks) * 100
    
    avg_calls_saved = sum(r["calls_saved"] for r in results) / total_stocks
    avg_calls_reduction = sum(r["calls_reduction_pct"] for r in results) / total_stocks
    avg_time_saved = sum(r["time_saved"] for r in results) / total_stocks
    avg_time_reduction = sum(r["time_reduction_pct"] for r in results) / total_stocks
    
    print(f"\n{'='*80}")
    print(f"BATCH SUMMARY")
    print(f"{'='*80}")
    print(f"\nStocks Analyzed: {total_stocks}")
    print(f"\nDecision Agreement:")
    print(f"  Matches: {decisions_match}/{total_stocks}")
    print(f"  Agreement Rate: {agreement_rate:.1f}%")
    
    print(f"\nAverage LLM Call Savings:")
    print(f"  Calls Saved: {avg_calls_saved:.1f} per stock")
    print(f"  Reduction: {avg_calls_reduction:.1f}%")
    
    print(f"\nAverage Time Savings:")
    print(f"  Time Saved: {avg_time_saved:.2f}s per stock")
    print(f"  Reduction: {avg_time_reduction:.1f}%")
    
    # Cost projection
    # Assume ~$0.003 per call average (mix of quick and deep models)
    cost_per_call = 0.003
    calls_saved_per_stock = avg_calls_saved
    cost_saved_per_stock = calls_saved_per_stock * cost_per_call
    
    portfolio_size = 500
    trading_days = 252
    
    annual_savings = cost_saved_per_stock * portfolio_size * trading_days
    
    print(f"\nProjected Cost Savings:")
    print(f"  Per Stock: ${cost_saved_per_stock:.4f}")
    print(f"  Per Run (500 stocks): ${cost_saved_per_stock * portfolio_size:.2f}")
    print(f"  Annual (252 days): ${annual_savings:,.2f}")
    
    print(f"\n{'='*80}")
    
    return {
        "total_stocks": total_stocks,
        "decisions_match": decisions_match,
        "agreement_rate": agreement_rate,
        "avg_calls_saved": avg_calls_saved,
        "avg_calls_reduction_pct": avg_calls_reduction,
        "avg_time_saved": avg_time_saved,
        "avg_time_reduction_pct": avg_time_reduction,
        "annual_savings": annual_savings,
        "results": results,
    }


# =============================================================================
# EXAMPLES
# =============================================================================

def example_1_single_stock():
    """Example 1: Test single stock in both modes."""
    print("\n" + "="*80)
    print("EXAMPLE 1: Single Stock Comparison")
    print("="*80)
    
    result = compare_modes("AAPL", "2025-01-15")
    return result


def example_2_multiple_stocks():
    """Example 2: Test multiple stocks."""
    print("\n" + "="*80)
    print("EXAMPLE 2: Multiple Stock Comparison")
    print("="*80)
    
    tickers = ["AAPL", "MSFT", "GOOGL", "TSLA", "JPM"]
    date = "2025-01-15"
    
    summary = batch_comparison(tickers, date)
    return summary


def example_3_call_breakdown():
    """Example 3: Detailed call breakdown analysis."""
    print("\n" + "="*80)
    print("EXAMPLE 3: LLM Call Breakdown Analysis")
    print("="*80)
    
    configs = {
        "Original (full debate)": {
            "max_debate_rounds": 1,
            "max_risk_discuss_rounds": 1,
        },
        "Optimized (no cross-ex)": {
            "max_debate_rounds": 0,
            "max_risk_discuss_rounds": 0,
        },
    }
    
    print("\nLLM Call Breakdown by Configuration:\n")
    print(f"{'Configuration':<30} {'Calls':<10} {'Breakdown'}")
    print("-" * 80)
    
    for name, config in configs.items():
        full_config = DEFAULT_CONFIG.copy()
        full_config.update(config)
        
        has_unified = (config["max_risk_discuss_rounds"] == 0)
        estimates = estimate_llm_calls(full_config, has_unified)
        
        breakdown = (f"A:{estimates['analysts']} + "
                    f"IR:{estimates['investment_research']} + "
                    f"RA:{estimates['risk_analysis']} + "
                    f"T:{estimates['trader']} + "
                    f"O:{estimates['optimizer']}")
        
        print(f"{name:<30} {estimates['total']:<10} {breakdown}")
    
    print("-" * 80)
    print("\nLegend: A=Analysts, IR=Investment Research, RA=Risk Analysis,")
    print("        T=Trader, O=Optimizer")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        example = sys.argv[1]
        if example == "1":
            example_1_single_stock()
        elif example == "2":
            example_2_multiple_stocks()
        elif example == "3":
            example_3_call_breakdown()
        else:
            print(f"Unknown example: {example}")
            print("Usage: python test_debate_optimization.py [1|2|3]")
    else:
        # Run example 1 by default
        print("\nRunning Example 1 (single stock comparison)...")
        print("To run other examples:")
        print("  python test_debate_optimization.py 1  # Single stock")
        print("  python test_debate_optimization.py 2  # Multiple stocks")
        print("  python test_debate_optimization.py 3  # Call breakdown")
        print()
        
        example_1_single_stock()

