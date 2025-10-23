# Cost Optimization Guide for Multi-Agent Trading Pipeline

## Executive Summary

Your current pipeline runs **15-20+ LLM calls per stock**, which becomes extremely expensive when analyzing a full portfolio (e.g., 503 stocks in your S&P 500 universe). This guide provides a detailed roadmap to reduce costs by 70-90% while maintaining analytical quality.

## Current Architecture Cost Analysis

### Per-Stock Agent Execution Flow

```
For EACH stock, the pipeline runs:

1. ANALYSTS (4 LLM calls)
   ├── Market Analyst (quick_think_llm)
   ├── Social Media Analyst (quick_think_llm)  
   ├── News Analyst (quick_think_llm)
   └── Fundamentals Analyst (quick_think_llm)

2. INVESTMENT RESEARCH (2-8+ LLM calls, depends on max_debate_rounds)
   ├── Bull Researcher (deep_think_llm)
   ├── Bear Researcher (deep_think_llm)
   ├── [If max_debate_rounds > 1]
   │   ├── Bull Researcher Ask (deep_think_llm)
   │   ├── Bull Researcher Ans (deep_think_llm)
   │   ├── Bear Researcher Ask (deep_think_llm)
   │   └── Bear Researcher Ans (deep_think_llm)
   └── Research Manager (deep_think_llm) - Synthesizes debate

3. TRADING (1 LLM call)
   └── Trader (quick_think_llm) - Creates investment plan

4. RISK ANALYSIS (3-9+ LLM calls, depends on max_risk_discuss_rounds)
   ├── Risky Analyst (quick_think_llm)
   ├── Safe Analyst (quick_think_llm)
   ├── Neutral Analyst (quick_think_llm)
   ├── [If max_risk_discuss_rounds > 1]
   │   ├── Risky Analyst Ask (quick_think_llm)
   │   ├── Risky Analyst Ans (quick_think_llm)
   │   ├── Safe Analyst Ask (quick_think_llm)
   │   └── Safe Analyst Ans (quick_think_llm)
   └── Risk Judge (deep_think_llm) - Final risk assessment

5. PORTFOLIO MANAGEMENT (1 LLM call)
   └── Portfolio Optimizer (deep_think_llm) - Final decision

TOTAL: ~15-20 LLM calls per stock (minimum with debate_rounds=1)
       ~30-40 LLM calls per stock (with debate_rounds=2)
```

### Cost Calculation Example

**Assumptions:**
- Quick thinking model (gpt-4o-mini): $0.15/$0.60 per 1M tokens (input/output)
- Deep thinking model (gpt-4.1-nano): ~$3/$15 per 1M tokens (estimated)
- Average tokens per call: ~2K input, 1K output
- Portfolio size: 500 stocks

**Cost per Stock (Minimum, debate_rounds=1):**
- Analysts (4 × quick): $0.0018
- Bull/Bear Researchers (2 × deep): $0.024
- Research Manager (1 × deep): $0.012
- Trader (1 × quick): $0.00045
- Risk Analysts (3 × quick): $0.00135
- Risk Judge (1 × deep): $0.012
- Portfolio Optimizer (1 × deep): $0.012
**Total per stock: ~$0.065**

**Portfolio Cost:**
- 500 stocks × $0.065 = **$32.50 per analysis run**
- Daily backtesting (252 days): **$8,190/year**
- With debate_rounds=2: **$15,000+/year**

## Optimization Strategies

### Strategy 1: Selective Analyst Execution ⭐ **HIGHEST IMPACT**

**Problem:** All 4 analysts run for every stock, regardless of whether they provide valuable insights.

**Solution:** Implement conditional analyst execution based on stock characteristics.

```python
# In tradingagents/graph/trading_graph.py

def get_required_analysts(ticker: str, date: str, portfolio_context: dict) -> list:
    """Determine which analysts are needed for this stock."""
    required = ["market"]  # Market analysis always needed
    
    # Social media analyst only for high-retail-interest stocks
    retail_tickers = ["TSLA", "GME", "AMC", "NVDA", "AAPL", "PLTR", "MSTR"]
    if ticker in retail_tickers:
        required.append("social")
    
    # News analyst only for stocks with recent significant news
    if has_significant_news(ticker, date):  # Check news volume/importance
        required.append("news")
    
    # Fundamentals analyst only for value-focused analysis or quarterly results
    if needs_fundamental_analysis(ticker, date):
        required.append("fundamentals")
    
    return required

# Usage:
required_analysts = get_required_analysts(ticker, date, portfolio)
ta = TradingAgentsGraph(selected_analysts=required_analysts, config=config)
```

**Expected Savings:** 30-50% reduction (2-3 analysts vs 4)

**Implementation Priority:** HIGH
**Risk:** LOW (can A/B test with full analysis)

---

### Strategy 2: Portfolio-Level Batch Analysis

**Problem:** Macroeconomic and market-wide analysis is repeated 500 times (once per stock).

**Solution:** Run market-wide analysis once, share results across all stocks.

```python
# New: tradingagents/agents/batch_analyzer.py

class BatchMarketAnalyzer:
    """Runs market-wide analysis once and caches for all stocks."""
    
    def analyze_market_conditions(self, date: str) -> dict:
        """One-time market analysis shared across all stocks."""
        return {
            "market_sentiment": self.get_market_sentiment(date),
            "sector_analysis": self.get_sector_performance(date),
            "macro_indicators": self.get_macro_indicators(date),
            "vix_analysis": self.get_volatility_regime(date),
            "market_regime": self.classify_market_regime(date),
        }
    
    def analyze_sector(self, sector: str, date: str) -> dict:
        """One-time sector analysis shared across sector stocks."""
        return {
            "sector_sentiment": "...",
            "sector_flows": "...",
            "sector_leadership": "..."
        }

# Modified workflow:
batch_analyzer = BatchMarketAnalyzer(config)
market_context = batch_analyzer.analyze_market_conditions(date)  # Once!

sector_contexts = {}
for sector in sectors:
    sector_contexts[sector] = batch_analyzer.analyze_sector(sector, date)

# Then for each stock:
for ticker in portfolio:
    stock_sector = get_sector(ticker)
    
    # Pass pre-computed context to reduce per-stock analysis
    state = {
        "market_context": market_context,
        "sector_context": sector_contexts[stock_sector],
        # ... rest of state
    }
    
    # Analysts can now skip redundant market-wide analysis
    result = ta.propagate(ticker, date, context=state)
```

**Expected Savings:** 15-25% reduction
**Implementation Priority:** HIGH  
**Risk:** LOW (improves consistency)

---

### Strategy 3: Tiered Analysis (Filter → Deep Dive)

**Problem:** Every stock gets full deep analysis, even obvious holds.

**Solution:** Quick filter pass, then deep analysis only for candidates.

```python
# New: tradingagents/graph/tiered_analysis.py

class TieredAnalysisPipeline:
    def __init__(self, config):
        self.quick_filter_graph = TradingAgentsGraph(
            selected_analysts=["market"],  # Only market analyst
            config={**config, "max_debate_rounds": 0}  # Skip debate
        )
        self.deep_analysis_graph = TradingAgentsGraph(
            selected_analysts=["market", "social", "news", "fundamentals"],
            config=config  # Full configuration
        )
    
    def analyze_portfolio(self, tickers: list, date: str) -> dict:
        """Two-pass analysis: filter then deep dive."""
        
        # PASS 1: Quick filter (market analyst only, no debate)
        candidates = []
        for ticker in tickers:
            quick_result = self.quick_filter_graph.propagate(ticker, date)
            
            # Filter criteria
            if self._is_actionable(quick_result):
                candidates.append(ticker)
        
        print(f"Quick filter: {len(candidates)}/{len(tickers)} candidates")
        
        # PASS 2: Deep analysis (full pipeline)
        decisions = {}
        for ticker in candidates:
            deep_result = self.deep_analysis_graph.propagate(ticker, date)
            decisions[ticker] = deep_result
        
        # Auto-HOLD for filtered-out stocks
        for ticker in tickers:
            if ticker not in candidates:
                decisions[ticker] = {"decision": "HOLD", "rationale": "Filtered out"}
        
        return decisions
    
    def _is_actionable(self, result: dict) -> bool:
        """Determine if stock warrants deep analysis."""
        # Extract key signals from quick analysis
        price_change = result.get("price_change_pct", 0)
        volume_surge = result.get("volume_ratio", 1.0)
        technical_signal = result.get("technical_strength", 0)
        
        # Only deep dive if significant activity/signals
        return (
            abs(price_change) > 2.0 or  # >2% price move
            volume_surge > 1.5 or        # 50% above avg volume
            abs(technical_signal) > 70   # Strong technical signal
        )

# Usage:
tiered = TieredAnalysisPipeline(config)
decisions = tiered.analyze_portfolio(sp500_tickers, "2025-01-15")
```

**Expected Savings:** 50-70% reduction (only 30-50% of stocks get full analysis)
**Implementation Priority:** HIGH
**Risk:** MEDIUM (could miss opportunities, needs validation)

---

### Strategy 4: Simplify Debate Structure

**Problem:** Multiple debate rounds with ask/answer cycles are expensive.

**Solution:** Simplified debate or direct synthesis.

#### Option A: Single-Round Direct Debate
```python
# Remove cross-examination nodes:
# - Bull Researcher Ask
# - Bull Researcher Ans  
# - Bear Researcher Ask
# - Bear Researcher Ans

# Keep only:
workflow.add_node("Bull Researcher", bull_researcher_node)
workflow.add_node("Bear Researcher", bear_researcher_node)
workflow.add_node("Research Manager", research_manager_node)

# Direct flow:
workflow.add_edge("Last Analyst", "Bull Researcher")
workflow.add_edge("Bull Researcher", "Bear Researcher")
workflow.add_edge("Bear Researcher", "Research Manager")
```

**Savings:** 4-6 LLM calls eliminated per stock
**Impact:** 25-30% cost reduction

#### Option B: Ensemble Without Debate
```python
def create_ensemble_researcher(llm):
    """Single agent considering both bull and bear perspectives."""
    
    def ensemble_node(state):
        prompt = f"""Analyze {ticker} from BOTH bullish and bearish perspectives.
        
        Market Data: {market_report}
        News: {news_report}
        
        Provide:
        1. Bull case (key arguments)
        2. Bear case (key arguments)  
        3. Balanced recommendation
        4. Confidence level
        
        Be concise but thorough."""
        
        response = llm.invoke(prompt)
        return {"investment_plan": response.content}
    
    return ensemble_node
```

**Savings:** 6-8 LLM calls → 1 LLM call
**Impact:** 40-50% cost reduction in research phase
**Risk:** MEDIUM (loses adversarial tension, but faster)

---

### Strategy 5: Reduce Risk Analysis Agents

**Problem:** 3 risk agents (Risky, Safe, Neutral) + debate cycles.

**Solution:** Consolidate to single risk analysis agent.

```python
def create_unified_risk_analyst(llm):
    """Single agent analyzing risk from multiple perspectives."""
    
    def unified_risk_node(state):
        prompt = f"""Perform comprehensive risk analysis for {ticker}.
        
        Investment Plan: {trader_plan}
        
        Analyze:
        1. Upside risks (aggressive perspective)
        2. Downside risks (conservative perspective)
        3. Neutral/baseline risks
        4. Net risk/reward assessment
        5. Position sizing recommendation
        
        Provide balanced risk judgment."""
        
        response = llm.invoke(prompt)
        return {"risk_assessment": response.content}
    
    return unified_risk_node

# Simplified workflow:
workflow.add_edge("Trader", "Unified Risk Analyst")
workflow.add_edge("Unified Risk Analyst", "Portfolio Optimizer")
```

**Savings:** 7-9 LLM calls → 1 LLM call
**Impact:** 30-40% reduction in risk phase
**Risk:** MEDIUM

---

### Strategy 6: Caching and Reuse

**Problem:** Same data fetched/analyzed multiple times.

**Solution:** Implement multi-level caching.

```python
# New: tradingagents/cache/analysis_cache.py

class AnalysisCache:
    """Cache analysis results for reuse."""
    
    def __init__(self, ttl_hours: int = 24):
        self.cache = {}
        self.ttl = timedelta(hours=ttl_hours)
    
    def get_cached_analyst_report(
        self, 
        analyst_type: str, 
        ticker: str, 
        date: str
    ) -> Optional[dict]:
        """Get cached analyst report if fresh."""
        key = f"{analyst_type}:{ticker}:{date}"
        
        if key in self.cache:
            cached_time, result = self.cache[key]
            if datetime.now() - cached_time < self.ttl:
                return result
        
        return None
    
    def cache_analyst_report(
        self, 
        analyst_type: str, 
        ticker: str, 
        date: str, 
        result: dict
    ):
        """Cache analyst report."""
        key = f"{analyst_type}:{ticker}:{date}"
        self.cache[key] = (datetime.now(), result)
    
    def get_batch_news_analysis(self, tickers: list, date: str) -> dict:
        """Fetch news for multiple stocks in one call."""
        # Instead of N news API calls, do one batch call
        all_news = self._batch_fetch_news(tickers, date)
        
        # Distribute to individual stocks
        return {
            ticker: self._filter_news_for_ticker(all_news, ticker)
            for ticker in tickers
        }

# Usage in graph:
cache = AnalysisCache(ttl_hours=6)

# Before running analyst:
cached = cache.get_cached_analyst_report("market", ticker, date)
if cached:
    return cached

# After running analyst:
cache.cache_analyst_report("market", ticker, date, result)
```

**Savings:** 10-20% reduction (varies by backtest)
**Implementation Priority:** MEDIUM
**Risk:** LOW

---

### Strategy 7: Model Selection Strategy

**Problem:** Using expensive models where cheaper ones suffice.

**Solution:** Tiered model usage based on task criticality.

```python
# Recommended model tiers:
config = {
    # Critical synthesis tasks (final decisions)
    "critical_llm": "gpt-4o",           # $5/$15 per 1M tokens
    
    # Complex reasoning (debate, analysis)  
    "deep_think_llm": "gpt-4o-mini",    # $0.15/$0.60 per 1M tokens
    
    # Quick tasks (initial analysis, summaries)
    "quick_think_llm": "gpt-4o-mini",   # $0.15/$0.60 per 1M tokens
    
    # Ultra-cheap for filtering/classification
    "filter_llm": "gpt-3.5-turbo",      # $0.50/$1.50 per 1M tokens
}

# Apply models by agent type:
agent_models = {
    "analysts": config["quick_think_llm"],
    "researchers": config["deep_think_llm"],
    "research_manager": config["critical_llm"],  # Key decision point
    "trader": config["quick_think_llm"],
    "risk_analysts": config["quick_think_llm"],
    "risk_judge": config["deep_think_llm"],
    "portfolio_optimizer": config["critical_llm"],  # Key decision point
}
```

**Savings:** 40-60% reduction if switching from high-end models
**Implementation Priority:** HIGH
**Risk:** LOW (start conservative, tune over time)

---

## Implementation Roadmap

### Phase 1: Quick Wins (Week 1) - 40% Cost Reduction
1. ✅ Set `max_debate_rounds = 0` (skip cross-examination)
2. ✅ Set `max_risk_discuss_rounds = 0` (skip risk cross-examination)
3. ✅ Use cheaper models: Switch deep_think_llm to gpt-4o-mini
4. ✅ Remove macroeconomic analyst from default selected_analysts

**Code changes:**
```python
# main.py or testingLoopMultithreaded.py
config = DEFAULT_CONFIG.copy()
config["max_debate_rounds"] = 0  # Changed from 1
config["max_risk_discuss_rounds"] = 0  # Changed from 1
config["quick_think_llm"] = "gpt-4o-mini"
config["deep_think_llm"] = "gpt-4o-mini"  # Downgrade from gpt-4.1-nano

# Remove unnecessary analysts
ta = TradingAgentsGraph(
    selected_analysts=["market", "fundamentals"],  # Only essential 2
    config=config
)
```

### Phase 2: Structural Changes (Week 2-3) - Additional 30% Reduction
1. Implement Strategy 2: Batch market analysis
2. Implement Strategy 4B: Ensemble researcher (no debate)
3. Implement Strategy 5: Unified risk analyst

**Expected total reduction: 70%** ($32.50 → $10/run)

### Phase 3: Advanced Optimization (Week 4+) - Additional 10-20% Reduction
1. Implement Strategy 3: Tiered analysis
2. Implement Strategy 6: Caching layer
3. Implement Strategy 1: Conditional analyst execution

**Expected total reduction: 80-85%** ($32.50 → $5-7/run)

---

## Validation and Testing

### A/B Testing Framework

```python
# Compare optimized vs full pipeline
def compare_pipelines(tickers: list, date: str):
    # Full pipeline (baseline)
    full_config = DEFAULT_CONFIG.copy()
    full_config["max_debate_rounds"] = 1
    full_graph = TradingAgentsGraph(
        selected_analysts=["market", "social", "news", "fundamentals"],
        config=full_config
    )
    
    # Optimized pipeline
    opt_config = DEFAULT_CONFIG.copy()
    opt_config["max_debate_rounds"] = 0
    opt_config["deep_think_llm"] = "gpt-4o-mini"
    opt_graph = TradingAgentsGraph(
        selected_analysts=["market", "fundamentals"],
        config=opt_config
    )
    
    results = {
        "full": {},
        "optimized": {},
        "cost_full": 0,
        "cost_opt": 0,
    }
    
    for ticker in tickers:
        full_result = full_graph.propagate(ticker, date)
        opt_result = opt_graph.propagate(ticker, date)
        
        results["full"][ticker] = full_result[1]  # decision
        results["optimized"][ticker] = opt_result[1]
        
        # Track costs (approximate)
        results["cost_full"] += 0.065  # per stock
        results["cost_opt"] += 0.020   # estimated
    
    # Compare decisions
    agreement = sum(
        1 for t in tickers 
        if results["full"][t] == results["optimized"][t]
    )
    
    print(f"Decision agreement: {agreement}/{len(tickers)} ({100*agreement/len(tickers):.1f}%)")
    print(f"Cost full: ${results['cost_full']:.2f}")
    print(f"Cost optimized: ${results['cost_opt']:.2f}")
    print(f"Savings: {100*(1-results['cost_opt']/results['cost_full']):.1f}%")
    
    return results
```

### Performance Metrics

Track these metrics during optimization:

```python
metrics = {
    "cost_per_run": 0.0,
    "cost_per_stock": 0.0,
    "llm_calls_per_stock": 0,
    "execution_time": 0.0,
    "decision_accuracy": 0.0,  # vs baseline
    "sharpe_ratio": 0.0,       # portfolio performance
    "max_drawdown": 0.0,
}
```

---

## Configuration Templates

### Ultra-Low-Cost Configuration (90% reduction)
```python
ULTRA_LOW_COST_CONFIG = {
    **DEFAULT_CONFIG,
    "max_debate_rounds": 0,
    "max_risk_discuss_rounds": 0,
    "quick_think_llm": "gpt-4o-mini",
    "deep_think_llm": "gpt-4o-mini",
    "selected_analysts": ["market"],  # Only market analyst
    "enable_tiered_analysis": True,
    "filter_threshold": 0.02,  # Only analyze if >2% signal
}
# Cost per stock: ~$0.005
# Portfolio cost: ~$2.50
```

### Balanced Configuration (70% reduction)
```python
BALANCED_CONFIG = {
    **DEFAULT_CONFIG,
    "max_debate_rounds": 0,
    "max_risk_discuss_rounds": 0,
    "quick_think_llm": "gpt-4o-mini",
    "deep_think_llm": "gpt-4o-mini",
    "selected_analysts": ["market", "fundamentals"],
    "enable_ensemble_researcher": True,
    "enable_unified_risk": True,
}
# Cost per stock: ~$0.015
# Portfolio cost: ~$7.50
```

### Quality-Focused Configuration (50% reduction)
```python
QUALITY_CONFIG = {
    **DEFAULT_CONFIG,
    "max_debate_rounds": 0,  # No cross-examination
    "max_risk_discuss_rounds": 0,
    "quick_think_llm": "gpt-4o-mini",
    "deep_think_llm": "gpt-4o",  # Keep higher quality for key decisions
    "selected_analysts": ["market", "social", "news", "fundamentals"],
    "enable_batch_market_analysis": True,
    "enable_caching": True,
}
# Cost per stock: ~$0.025
# Portfolio cost: ~$12.50
```

---

## Summary

| Strategy | Complexity | Savings | Risk | Priority |
|----------|-----------|---------|------|----------|
| Remove cross-examination debate | LOW | 25-30% | LOW | ⭐⭐⭐ |
| Use cheaper models | LOW | 40-60% | LOW | ⭐⭐⭐ |
| Reduce analysts (4→2) | LOW | 20-30% | LOW | ⭐⭐⭐ |
| Batch market analysis | MEDIUM | 15-25% | LOW | ⭐⭐ |
| Ensemble researcher | MEDIUM | 40-50% | MEDIUM | ⭐⭐ |
| Unified risk analyst | MEDIUM | 30-40% | MEDIUM | ⭐⭐ |
| Tiered analysis | HIGH | 50-70% | MEDIUM | ⭐ |
| Caching layer | HIGH | 10-20% | LOW | ⭐ |

**Recommended Approach:**
1. Start with Phase 1 quick wins → 40% reduction immediately
2. Validate performance over 1 week of backtesting
3. If acceptable, implement Phase 2 → 70% total reduction
4. Monitor and fine-tune based on performance metrics

**Total Potential Savings: 80-90%**
- Current: $32.50/run × 252 days = $8,190/year
- Optimized: $3-5/run × 252 days = $750-1,250/year
- **Savings: $6,940-7,440/year**

