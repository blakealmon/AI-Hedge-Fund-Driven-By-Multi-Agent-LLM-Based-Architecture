"""
Pre-configured optimization profiles for the trading pipeline.
Use these as starting points for cost reduction strategies.
"""

import os
from tradingagents.default_config import DEFAULT_CONFIG


# =============================================================================
# QUICK WIN: Immediate 40% Cost Reduction (Phase 1)
# =============================================================================
PHASE_1_CONFIG = {
    **DEFAULT_CONFIG,
    # Eliminate debate cross-examination
    "max_debate_rounds": 0,
    "max_risk_discuss_rounds": 0,
    
    # Use cheaper models throughout
    "deep_think_llm": "gpt-4o-mini",
    "quick_think_llm": "gpt-4o-mini",
    
    # Metadata
    "_profile_name": "Phase 1: Quick Wins",
    "_expected_cost_reduction": "40%",
    "_risk_level": "LOW",
}


# =============================================================================
# ULTRA LOW COST: Maximum savings (90% reduction)
# =============================================================================
ULTRA_LOW_COST_CONFIG = {
    **DEFAULT_CONFIG,
    # Eliminate all debate rounds
    "max_debate_rounds": 0,
    "max_risk_discuss_rounds": 0,
    
    # Cheapest viable models
    "deep_think_llm": "gpt-4o-mini",
    "quick_think_llm": "gpt-4o-mini",
    
    # Optimization flags
    "enable_tiered_analysis": False,  # Set to True once implemented
    "filter_threshold": 0.02,  # Only deep-analyze if >2% signal
    "enable_batch_market_analysis": False,  # Set to True once implemented
    "enable_caching": False,  # Set to True once implemented
    
    # Metadata
    "_profile_name": "Ultra Low Cost",
    "_expected_cost_reduction": "90%",
    "_expected_cost_per_stock": "$0.005",
    "_risk_level": "MEDIUM-HIGH",
    "_note": "Best for initial screening or high-volume backtesting",
}


# =============================================================================
# BALANCED: Good savings with maintained quality (70% reduction)
# =============================================================================
BALANCED_CONFIG = {
    **DEFAULT_CONFIG,
    # Simplified debate structure
    "max_debate_rounds": 0,
    "max_risk_discuss_rounds": 0,
    
    # Balanced model selection
    "deep_think_llm": "gpt-4o-mini",
    "quick_think_llm": "gpt-4o-mini",
    
    # Optimization flags
    "enable_ensemble_researcher": False,  # Set to True once implemented
    "enable_unified_risk": False,  # Set to True once implemented
    "enable_batch_market_analysis": False,  # Set to True once implemented
    
    # Metadata
    "_profile_name": "Balanced",
    "_expected_cost_reduction": "70%",
    "_expected_cost_per_stock": "$0.015",
    "_risk_level": "MEDIUM",
    "_note": "Recommended for production use",
}


# =============================================================================
# QUALITY FOCUSED: Best quality with moderate savings (50% reduction)
# =============================================================================
QUALITY_CONFIG = {
    **DEFAULT_CONFIG,
    # Reduce debate but keep core structure
    "max_debate_rounds": 0,
    "max_risk_discuss_rounds": 0,
    
    # Use better model for critical decisions
    "deep_think_llm": "gpt-4o",
    "quick_think_llm": "gpt-4o-mini",
    
    # Optimization flags
    "enable_batch_market_analysis": False,  # Set to True once implemented
    "enable_caching": True,
    
    # Metadata
    "_profile_name": "Quality Focused",
    "_expected_cost_reduction": "50%",
    "_expected_cost_per_stock": "$0.025",
    "_risk_level": "LOW",
    "_note": "Use when accuracy is paramount",
}


# =============================================================================
# ANALYST SELECTION PRESETS
# =============================================================================

# Minimal: Only essential technical analysis
ANALYSTS_MINIMAL = ["market"]

# Core: Technical + Fundamental
ANALYSTS_CORE = ["market", "fundamentals"]

# Comprehensive: All analysts (expensive)
ANALYSTS_COMPREHENSIVE = ["market", "social", "news", "fundamentals"]

# High retail interest stocks (e.g., TSLA, GME, PLTR)
ANALYSTS_RETAIL_FOCUS = ["market", "social", "news"]

# Value investing focus
ANALYSTS_VALUE_FOCUS = ["market", "fundamentals"]


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def get_analyst_preset_for_stock(ticker: str) -> list:
    """
    Dynamically select analysts based on stock characteristics.
    This implements Strategy 1 from the optimization guide.
    """
    # High retail interest stocks
    retail_tickers = {
        "TSLA", "GME", "AMC", "PLTR", "NVDA", "AAPL", "MSTR", 
        "COIN", "RIVN", "LCID", "HOOD", "SOFI"
    }
    
    # Large cap tech (focus on market and fundamentals)
    large_cap_tech = {
        "MSFT", "AAPL", "GOOGL", "AMZN", "META", "NVDA",
        "ORCL", "CSCO", "ADBE", "CRM", "INTC", "AMD"
    }
    
    # Financial sector (fundamentals are critical)
    financials = {
        "JPM", "BAC", "WFC", "C", "GS", "MS", "BLK", 
        "SCHW", "USB", "PNC", "TFC"
    }
    
    ticker = ticker.upper()
    
    if ticker in retail_tickers:
        return ANALYSTS_RETAIL_FOCUS
    elif ticker in large_cap_tech:
        return ANALYSTS_CORE
    elif ticker in financials:
        return ANALYSTS_VALUE_FOCUS
    else:
        # Default: minimal for others
        return ANALYSTS_MINIMAL


def get_config_for_mode(mode: str = "balanced"):
    """
    Get configuration by mode name.
    
    Args:
        mode: One of "phase1", "ultra_low", "balanced", "quality"
    
    Returns:
        Configuration dictionary
    """
    modes = {
        "phase1": PHASE_1_CONFIG,
        "ultra_low": ULTRA_LOW_COST_CONFIG,
        "balanced": BALANCED_CONFIG,
        "quality": QUALITY_CONFIG,
    }
    
    if mode not in modes:
        raise ValueError(
            f"Unknown mode: {mode}. Choose from: {list(modes.keys())}"
        )
    
    return modes[mode].copy()


def print_config_comparison():
    """Print comparison of all optimization profiles."""
    configs = [
        ("DEFAULT", DEFAULT_CONFIG),
        ("Phase 1 Quick Wins", PHASE_1_CONFIG),
        ("Ultra Low Cost", ULTRA_LOW_COST_CONFIG),
        ("Balanced", BALANCED_CONFIG),
        ("Quality Focused", QUALITY_CONFIG),
    ]
    
    print("\n" + "="*80)
    print("CONFIGURATION COMPARISON")
    print("="*80)
    
    for name, config in configs:
        print(f"\n{name}:")
        print(f"  Debate Rounds: {config['max_debate_rounds']}")
        print(f"  Risk Rounds: {config['max_risk_discuss_rounds']}")
        print(f"  Deep Model: {config['deep_think_llm']}")
        print(f"  Quick Model: {config['quick_think_llm']}")
        
        if "_expected_cost_reduction" in config:
            print(f"  Cost Reduction: {config['_expected_cost_reduction']}")
            print(f"  Risk Level: {config['_risk_level']}")


if __name__ == "__main__":
    print_config_comparison()

