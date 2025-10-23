#!/usr/bin/env python3
"""
Example: Running optimized backtest with cost tracking.

This demonstrates how to use the optimized configurations and track
actual cost savings compared to the default configuration.
"""

import os
import sys
from pathlib import Path
from datetime import datetime
import json

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from tradingagents.graph.trading_graph import TradingAgentsGraph
from tradingagents.config.optimized_configs import (
    PHASE_1_CONFIG,
    BALANCED_CONFIG,
    ULTRA_LOW_COST_CONFIG,
    get_analyst_preset_for_stock,
    get_config_for_mode,
)


class CostTracker:
    """Track LLM costs during execution."""
    
    # Approximate costs per 1M tokens (input/output)
    MODEL_COSTS = {
        "gpt-4o": (5.00, 15.00),
        "gpt-4o-mini": (0.15, 0.60),
        "gpt-4.1-nano": (3.00, 15.00),
        "gpt-3.5-turbo": (0.50, 1.50),
    }
    
    def __init__(self):
        self.calls = []
        self.total_input_tokens = 0
        self.total_output_tokens = 0
        self.total_cost = 0.0
    
    def track_call(self, model: str, input_tokens: int, output_tokens: int):
        """Track a single LLM call."""
        if model not in self.MODEL_COSTS:
            print(f"Warning: Unknown model {model}, using gpt-4o-mini pricing")
            model = "gpt-4o-mini"
        
        input_cost, output_cost = self.MODEL_COSTS[model]
        
        cost = (
            (input_tokens / 1_000_000) * input_cost +
            (output_tokens / 1_000_000) * output_cost
        )
        
        self.calls.append({
            "model": model,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "cost": cost,
        })
        
        self.total_input_tokens += input_tokens
        self.total_output_tokens += output_tokens
        self.total_cost += cost
    
    def get_summary(self) -> dict:
        """Get cost summary."""
        return {
            "total_calls": len(self.calls),
            "total_input_tokens": self.total_input_tokens,
            "total_output_tokens": self.total_output_tokens,
            "total_tokens": self.total_input_tokens + self.total_output_tokens,
            "total_cost": round(self.total_cost, 4),
            "avg_cost_per_call": round(self.total_cost / max(len(self.calls), 1), 6),
        }
    
    def print_summary(self):
        """Print formatted cost summary."""
        summary = self.get_summary()
        print("\n" + "="*60)
        print("COST SUMMARY")
        print("="*60)
        print(f"Total LLM Calls: {summary['total_calls']}")
        print(f"Total Tokens: {summary['total_tokens']:,}")
        print(f"  Input: {summary['total_input_tokens']:,}")
        print(f"  Output: {summary['total_output_tokens']:,}")
        print(f"Total Cost: ${summary['total_cost']:.4f}")
        print(f"Avg Cost/Call: ${summary['avg_cost_per_call']:.6f}")
        print("="*60)


def run_single_stock_analysis(
    ticker: str,
    date: str,
    config_mode: str = "balanced",
    adaptive_analysts: bool = True
) -> dict:
    """
    Run analysis for a single stock with cost tracking.
    
    Args:
        ticker: Stock ticker symbol
        date: Analysis date (YYYY-MM-DD)
        config_mode: One of "phase1", "balanced", "ultra_low", "quality"
        adaptive_analysts: Use dynamic analyst selection
    
    Returns:
        Dictionary with decision and cost information
    """
    print(f"\n{'='*60}")
    print(f"Analyzing {ticker} on {date}")
    print(f"Configuration: {config_mode}")
    print(f"{'='*60}")
    
    # Get configuration
    config = get_config_for_mode(config_mode)
    
    # Select analysts (adaptive or all)
    if adaptive_analysts:
        selected_analysts = get_analyst_preset_for_stock(ticker)
        print(f"Adaptive analysts selected: {selected_analysts}")
    else:
        selected_analysts = ["market", "social", "news", "fundamentals"]
        print(f"Using all analysts: {selected_analysts}")
    
    # Initialize graph
    ta = TradingAgentsGraph(
        selected_analysts=selected_analysts,
        debug=False,
        config=config
    )
    
    # Run analysis
    start_time = datetime.now()
    final_state, decision = ta.propagate(ticker, date)
    end_time = datetime.now()
    
    elapsed = (end_time - start_time).total_seconds()
    
    # Estimate costs based on configuration
    tracker = CostTracker()
    
    # Estimate token usage and costs
    # These are approximations - in production you'd track actual usage
    num_analysts = len(selected_analysts)
    debate_rounds = config.get("max_debate_rounds", 0)
    risk_rounds = config.get("max_risk_discuss_rounds", 0)
    
    # Analyst calls (assume ~2K input, ~1K output per call)
    for _ in range(num_analysts):
        tracker.track_call(config["quick_think_llm"], 2000, 1000)
    
    # Researcher calls
    if debate_rounds > 0:
        # Bull, Bear, Cross-ex cycles
        num_research_calls = 2 + (4 * debate_rounds)
        for _ in range(num_research_calls):
            tracker.track_call(config["deep_think_llm"], 3000, 1500)
    else:
        # Just Bull and Bear
        for _ in range(2):
            tracker.track_call(config["deep_think_llm"], 3000, 1500)
    
    # Research Manager
    tracker.track_call(config["deep_think_llm"], 4000, 2000)
    
    # Trader
    tracker.track_call(config["quick_think_llm"], 2000, 1000)
    
    # Risk analysis
    if risk_rounds > 0:
        num_risk_calls = 3 + (4 * risk_rounds)
        for _ in range(num_risk_calls):
            tracker.track_call(config["quick_think_llm"], 2000, 1000)
    else:
        # Just 3 risk analysts
        for _ in range(3):
            tracker.track_call(config["quick_think_llm"], 2000, 1000)
    
    # Risk Judge
    tracker.track_call(config["deep_think_llm"], 3000, 1500)
    
    # Portfolio Optimizer
    tracker.track_call(config["deep_think_llm"], 4000, 2000)
    
    tracker.print_summary()
    
    return {
        "ticker": ticker,
        "date": date,
        "decision": decision,
        "config_mode": config_mode,
        "analysts": selected_analysts,
        "elapsed_seconds": elapsed,
        "cost": tracker.get_summary(),
    }


def run_comparison_analysis(tickers: list, date: str):
    """
    Compare costs across different optimization modes.
    
    Args:
        tickers: List of stock tickers to analyze
        date: Analysis date
    """
    print("\n" + "="*80)
    print("COST COMPARISON ANALYSIS")
    print("="*80)
    
    modes = ["ultra_low", "balanced", "quality"]
    results = {}
    
    for mode in modes:
        print(f"\n{'='*80}")
        print(f"Running with {mode.upper()} configuration")
        print(f"{'='*80}")
        
        mode_results = []
        total_cost = 0
        
        for ticker in tickers:
            result = run_single_stock_analysis(
                ticker=ticker,
                date=date,
                config_mode=mode,
                adaptive_analysts=True
            )
            mode_results.append(result)
            total_cost += result["cost"]["total_cost"]
        
        results[mode] = {
            "stocks": mode_results,
            "total_cost": total_cost,
            "avg_cost_per_stock": total_cost / len(tickers),
        }
    
    # Print comparison
    print("\n" + "="*80)
    print("FINAL COMPARISON")
    print("="*80)
    print(f"{'Mode':<20} {'Total Cost':<15} {'Cost/Stock':<15} {'Savings vs Quality'}")
    print("-"*80)
    
    quality_cost = results["quality"]["total_cost"]
    
    for mode in modes:
        total = results[mode]["total_cost"]
        per_stock = results[mode]["avg_cost_per_stock"]
        savings = (1 - total / quality_cost) * 100 if quality_cost > 0 else 0
        
        print(f"{mode:<20} ${total:<14.4f} ${per_stock:<14.6f} {savings:>5.1f}%")


def run_portfolio_backtest(
    tickers: list,
    date: str,
    config_mode: str = "balanced",
    output_dir: str = "results/optimized"
):
    """
    Run full portfolio backtest with cost tracking.
    
    Args:
        tickers: List of all tickers in portfolio
        date: Analysis date
        config_mode: Optimization mode to use
        output_dir: Where to save results
    """
    print(f"\n{'='*80}")
    print(f"PORTFOLIO BACKTEST - {len(tickers)} stocks")
    print(f"Mode: {config_mode}")
    print(f"Date: {date}")
    print(f"{'='*80}")
    
    # Create output directory
    output_path = Path(output_dir) / date
    output_path.mkdir(parents=True, exist_ok=True)
    
    results = []
    total_cost = 0
    start_time = datetime.now()
    
    for i, ticker in enumerate(tickers, 1):
        print(f"\n[{i}/{len(tickers)}] Processing {ticker}...")
        
        try:
            result = run_single_stock_analysis(
                ticker=ticker,
                date=date,
                config_mode=config_mode,
                adaptive_analysts=True
            )
            results.append(result)
            total_cost += result["cost"]["total_cost"]
            
            # Save individual result
            with open(output_path / f"{ticker}.json", "w") as f:
                json.dump(result, f, indent=2)
        
        except Exception as e:
            print(f"Error processing {ticker}: {e}")
            results.append({
                "ticker": ticker,
                "error": str(e),
                "cost": {"total_cost": 0},
            })
    
    end_time = datetime.now()
    total_elapsed = (end_time - start_time).total_seconds()
    
    # Summary
    summary = {
        "date": date,
        "config_mode": config_mode,
        "total_stocks": len(tickers),
        "successful": len([r for r in results if "error" not in r]),
        "failed": len([r for r in results if "error" in r]),
        "total_cost": total_cost,
        "avg_cost_per_stock": total_cost / len(tickers),
        "total_elapsed_seconds": total_elapsed,
        "avg_seconds_per_stock": total_elapsed / len(tickers),
    }
    
    # Save summary
    with open(output_path / "summary.json", "w") as f:
        json.dump(summary, f, indent=2)
    
    # Print summary
    print("\n" + "="*80)
    print("BACKTEST COMPLETE")
    print("="*80)
    print(f"Stocks Analyzed: {summary['successful']}/{summary['total_stocks']}")
    print(f"Total Cost: ${summary['total_cost']:.2f}")
    print(f"Cost per Stock: ${summary['avg_cost_per_stock']:.4f}")
    print(f"Total Time: {summary['total_elapsed_seconds']:.1f}s")
    print(f"Time per Stock: {summary['avg_seconds_per_stock']:.1f}s")
    print(f"\nResults saved to: {output_path}")
    print("="*80)
    
    return summary


# =============================================================================
# EXAMPLES
# =============================================================================

def example_1_single_stock():
    """Example: Analyze a single stock with different modes."""
    print("\n" + "="*80)
    print("EXAMPLE 1: Single Stock Analysis")
    print("="*80)
    
    ticker = "AAPL"
    date = "2025-01-15"
    
    # Try different optimization modes
    for mode in ["ultra_low", "balanced", "quality"]:
        result = run_single_stock_analysis(
            ticker=ticker,
            date=date,
            config_mode=mode,
            adaptive_analysts=True
        )
        print(f"\nDecision for {ticker}: {result['decision']}")


def example_2_cost_comparison():
    """Example: Compare costs across modes for a few stocks."""
    print("\n" + "="*80)
    print("EXAMPLE 2: Cost Comparison")
    print("="*80)
    
    tickers = ["AAPL", "TSLA", "MSFT", "GOOGL", "JPM"]
    date = "2025-01-15"
    
    run_comparison_analysis(tickers, date)


def example_3_small_backtest():
    """Example: Run a small backtest with cost tracking."""
    print("\n" + "="*80)
    print("EXAMPLE 3: Small Backtest")
    print("="*80)
    
    # Sample of S&P 500 stocks
    tickers = [
        "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA",
        "TSLA", "META", "BRK.B", "UNH", "JNJ"
    ]
    date = "2025-01-15"
    
    summary = run_portfolio_backtest(
        tickers=tickers,
        date=date,
        config_mode="balanced",
        output_dir="results/optimized_example"
    )
    
    print(f"\nProjected annual cost (252 trading days): "
          f"${summary['total_cost'] * 252:.2f}")


if __name__ == "__main__":
    import sys
    
    # Run examples based on command line argument
    if len(sys.argv) > 1:
        example = sys.argv[1]
        if example == "1":
            example_1_single_stock()
        elif example == "2":
            example_2_cost_comparison()
        elif example == "3":
            example_3_small_backtest()
        else:
            print(f"Unknown example: {example}")
            print("Usage: python optimized_backtest_example.py [1|2|3]")
    else:
        # Run all examples
        print("Running all examples...")
        example_1_single_stock()
        input("\nPress Enter to continue to Example 2...")
        example_2_cost_comparison()
        input("\nPress Enter to continue to Example 3...")
        example_3_small_backtest()

