"""
Explainability and Trust Framework for TradingAgents.
Addresses critical gap in AI decision explainability for financial services.
"""

import json
import pandas as pd
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
import numpy as np
from dataclasses import dataclass, asdict
from enum import Enum

class ConfidenceLevel(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"

class DecisionType(Enum):
    BUY = "buy"
    SELL = "sell"
    HOLD = "hold"

@dataclass
class DecisionExplanation:
    """Structured explanation for trading decisions."""
    decision: DecisionType
    confidence: ConfidenceLevel
    primary_reasoning: str
    supporting_evidence: List[str]
    risk_factors: List[str]
    agent_contributions: Dict[str, float]  # Agent name -> contribution weight
    data_sources: List[str]
    uncertainty_quantification: float  # 0-1 scale
    alternative_scenarios: List[str]
    timestamp: datetime

@dataclass
class AgentContribution:
    """Contribution analysis for individual agents."""
    agent_name: str
    contribution_score: float  # 0-1 scale
    key_insights: List[str]
    confidence_level: ConfidenceLevel
    data_quality_score: float  # 0-1 scale
    reasoning_chain: List[str]

class ExplainabilityFramework:
    """
    Comprehensive explainability framework for multi-agent trading decisions.
    Provides human-interpretable explanations and trust mechanisms.
    """
    
    def __init__(self):
        self.explanations = []
        self.agent_contributions = {}
        
    def generate_decision_explanation(self, 
                                    ticker: str,
                                    final_decision: str,
                                    agent_outputs: Dict[str, Any],
                                    market_data: Dict[str, Any],
                                    confidence_threshold: float = 0.7) -> DecisionExplanation:
        """
        Generate comprehensive explanation for trading decision.
        """
        # Analyze agent contributions
        agent_contribs = self._analyze_agent_contributions(agent_outputs)
        
        # Determine confidence level
        confidence = self._assess_decision_confidence(agent_contribs, confidence_threshold)
        
        # Extract primary reasoning
        primary_reasoning = self._extract_primary_reasoning(agent_contribs, final_decision)
        
        # Identify supporting evidence
        supporting_evidence = self._extract_supporting_evidence(agent_outputs, market_data)
        
        # Identify risk factors
        risk_factors = self._identify_risk_factors(agent_outputs, market_data)
        
        # Quantify uncertainty
        uncertainty = self._quantify_uncertainty(agent_contribs, market_data)
        
        # Generate alternative scenarios
        alternative_scenarios = self._generate_alternative_scenarios(agent_contribs, market_data)
        
        # Extract data sources
        data_sources = self._extract_data_sources(agent_outputs)
        
        explanation = DecisionExplanation(
            decision=DecisionType(final_decision.lower()),
            confidence=confidence,
            primary_reasoning=primary_reasoning,
            supporting_evidence=supporting_evidence,
            risk_factors=risk_factors,
            agent_contributions=agent_contribs,
            data_sources=data_sources,
            uncertainty_quantification=uncertainty,
            alternative_scenarios=alternative_scenarios,
            timestamp=datetime.now()
        )
        
        self.explanations.append(explanation)
        return explanation
    
    def _analyze_agent_contributions(self, agent_outputs: Dict[str, Any]) -> Dict[str, float]:
        """Analyze contribution of each agent to final decision."""
        contributions = {}
        
        # Weight agents based on their role and confidence
        agent_weights = {
            'market_analyst': 0.20,
            'social_media_analyst': 0.15,
            'news_analyst': 0.15,
            'fundamentals_analyst': 0.20,
            'bull_researcher': 0.15,
            'bear_researcher': 0.15,
            'risk_manager': 0.25,
            'portfolio_optimizer': 0.30
        }
        
        for agent_name, output in agent_outputs.items():
            if agent_name in agent_weights:
                # Extract confidence from agent output
                confidence = self._extract_agent_confidence(output)
                
                # Calculate weighted contribution
                base_weight = agent_weights.get(agent_name, 0.1)
                contributions[agent_name] = base_weight * confidence
        
        # Normalize contributions
        total_contribution = sum(contributions.values())
        if total_contribution > 0:
            contributions = {k: v/total_contribution for k, v in contributions.items()}
        
        return contributions
    
    def _extract_agent_confidence(self, agent_output: Any) -> float:
        """Extract confidence level from agent output."""
        if isinstance(agent_output, dict):
            # Look for confidence indicators
            confidence_indicators = ['confidence', 'certainty', 'strength', 'conviction']
            
            for indicator in confidence_indicators:
                if indicator in agent_output:
                    conf_value = agent_output[indicator]
                    if isinstance(conf_value, (int, float)):
                        return min(max(conf_value, 0), 1)  # Clamp to [0,1]
                    elif isinstance(conf_value, str):
                        conf_lower = conf_value.lower()
                        if 'high' in conf_lower:
                            return 0.8
                        elif 'medium' in conf_lower:
                            return 0.6
                        elif 'low' in conf_lower:
                            return 0.3
                        else:
                            return 0.5
            
            # Default confidence based on output quality
            return 0.5
        
        return 0.5  # Default confidence
    
    def _assess_decision_confidence(self, 
                                  agent_contributions: Dict[str, float],
                                  confidence_threshold: float) -> ConfidenceLevel:
        """Assess overall confidence in the decision."""
        # Calculate weighted confidence
        total_confidence = sum(agent_contributions.values())
        avg_confidence = total_confidence / len(agent_contributions) if agent_contributions else 0
        
        if avg_confidence >= confidence_threshold:
            return ConfidenceLevel.HIGH
        elif avg_confidence >= confidence_threshold * 0.7:
            return ConfidenceLevel.MEDIUM
        else:
            return ConfidenceLevel.LOW
    
    def _extract_primary_reasoning(self, 
                                 agent_contributions: Dict[str, float],
                                 final_decision: str) -> str:
        """Extract primary reasoning for the decision."""
        # Find top contributing agents
        top_agents = sorted(agent_contributions.items(), key=lambda x: x[1], reverse=True)[:3]
        
        reasoning_parts = []
        for agent_name, contribution in top_agents:
            if contribution > 0.1:  # Only include significant contributors
                reasoning_parts.append(f"{agent_name.replace('_', ' ').title()} ({contribution:.1%})")
        
        primary_reasoning = f"Decision to {final_decision.upper()} based primarily on insights from: {', '.join(reasoning_parts)}"
        
        return primary_reasoning
    
    def _extract_supporting_evidence(self, 
                                   agent_outputs: Dict[str, Any],
                                   market_data: Dict[str, Any]) -> List[str]:
        """Extract supporting evidence for the decision."""
        evidence = []
        
        # Extract evidence from agent outputs
        for agent_name, output in agent_outputs.items():
            if isinstance(output, dict):
                # Look for key evidence indicators
                evidence_keys = ['evidence', 'supporting_data', 'key_points', 'insights']
                
                for key in evidence_keys:
                    if key in output:
                        if isinstance(output[key], list):
                            evidence.extend(output[key])
                        elif isinstance(output[key], str):
                            evidence.append(output[key])
        
        # Extract evidence from market data
        if 'price_change' in market_data:
            evidence.append(f"Price movement: {market_data['price_change']:.2%}")
        
        if 'volume' in market_data:
            evidence.append(f"Trading volume: {market_data['volume']:,.0f}")
        
        # Limit evidence to most relevant items
        return evidence[:10]
    
    def _identify_risk_factors(self, 
                             agent_outputs: Dict[str, Any],
                             market_data: Dict[str, Any]) -> List[str]:
        """Identify key risk factors."""
        risk_factors = []
        
        # Extract risk factors from agent outputs
        for agent_name, output in agent_outputs.items():
            if isinstance(output, dict):
                # Look for risk indicators
                risk_keys = ['risks', 'concerns', 'challenges', 'uncertainties']
                
                for key in risk_keys:
                    if key in output:
                        if isinstance(output[key], list):
                            risk_factors.extend(output[key])
                        elif isinstance(output[key], str):
                            risk_factors.append(output[key])
        
        # Add market-based risk factors
        if 'volatility' in market_data and market_data['volatility'] > 0.3:
            risk_factors.append("High market volatility")
        
        if 'beta' in market_data and abs(market_data['beta']) > 1.5:
            risk_factors.append(f"High beta ({market_data['beta']:.2f}) - high market sensitivity")
        
        return risk_factors[:8]  # Limit to most important risks
    
    def _quantify_uncertainty(self, 
                            agent_contributions: Dict[str, float],
                            market_data: Dict[str, Any]) -> float:
        """Quantify uncertainty in the decision (0-1 scale)."""
        uncertainty_factors = []
        
        # Agent disagreement uncertainty
        if len(agent_contributions) > 1:
            contribution_values = list(agent_contributions.values())
            contribution_variance = np.var(contribution_values)
            uncertainty_factors.append(min(contribution_variance * 2, 1.0))
        
        # Market volatility uncertainty
        if 'volatility' in market_data:
            volatility_uncertainty = min(market_data['volatility'], 1.0)
            uncertainty_factors.append(volatility_uncertainty)
        
        # Data quality uncertainty
        if 'data_quality_score' in market_data:
            quality_uncertainty = 1.0 - market_data['data_quality_score']
            uncertainty_factors.append(quality_uncertainty)
        
        # Calculate weighted uncertainty
        if uncertainty_factors:
            return np.mean(uncertainty_factors)
        else:
            return 0.3  # Default moderate uncertainty
    
    def _generate_alternative_scenarios(self, 
                                      agent_contributions: Dict[str, float],
                                      market_data: Dict[str, Any]) -> List[str]:
        """Generate alternative scenarios for the decision."""
        scenarios = []
        
        # Bullish scenario
        if any('bull' in agent.lower() or 'positive' in str(output).lower() 
               for agent, output in agent_outputs.items()):
            scenarios.append("Bullish scenario: Strong positive momentum continues")
        
        # Bearish scenario
        if any('bear' in agent.lower() or 'negative' in str(output).lower() 
               for agent, output in agent_outputs.items()):
            scenarios.append("Bearish scenario: Market downturn or negative news")
        
        # Neutral scenario
        scenarios.append("Neutral scenario: Sideways movement with low volatility")
        
        # Risk-off scenario
        if 'volatility' in market_data and market_data['volatility'] > 0.2:
            scenarios.append("Risk-off scenario: High volatility leads to defensive positioning")
        
        return scenarios[:4]  # Limit to most relevant scenarios
    
    def _extract_data_sources(self, agent_outputs: Dict[str, Any]) -> List[str]:
        """Extract data sources used in the decision."""
        data_sources = set()
        
        # Common data sources
        source_mapping = {
            'market_analyst': 'Technical indicators, price data',
            'social_media_analyst': 'Social media sentiment, Reddit data',
            'news_analyst': 'News sentiment, Google News',
            'fundamentals_analyst': 'Financial statements, SEC filings',
            'bull_researcher': 'Research reports, analyst opinions',
            'bear_researcher': 'Risk assessments, contrarian views'
        }
        
        for agent_name in agent_outputs.keys():
            if agent_name in source_mapping:
                data_sources.add(source_mapping[agent_name])
        
        return list(data_sources)
    
    def generate_explainability_report(self, 
                                     explanation: DecisionExplanation,
                                     output_path: str = None) -> str:
        """Generate comprehensive explainability report."""
        if output_path is None:
            output_path = f"explainability_report_{explanation.timestamp.strftime('%Y%m%d_%H%M%S')}.md"
        
        report = f"""# Trading Decision Explanation Report

## Decision Summary

**Decision**: {explanation.decision.value.upper()}
**Confidence Level**: {explanation.confidence.value.upper()}
**Uncertainty**: {explanation.uncertainty_quantification:.1%}
**Timestamp**: {explanation.timestamp.strftime('%Y-%m-%d %H:%M:%S')}

## Primary Reasoning

{explanation.primary_reasoning}

## Agent Contributions

"""
        
        for agent_name, contribution in explanation.agent_contributions.items():
            report += f"- **{agent_name.replace('_', ' ').title()}**: {contribution:.1%}\n"
        
        report += f"""
## Supporting Evidence

"""
        for i, evidence in enumerate(explanation.supporting_evidence, 1):
            report += f"{i}. {evidence}\n"
        
        report += f"""
## Risk Factors

"""
        for i, risk in enumerate(explanation.risk_factors, 1):
            report += f"{i}. {risk}\n"
        
        report += f"""
## Alternative Scenarios

"""
        for i, scenario in enumerate(explanation.alternative_scenarios, 1):
            report += f"{i}. {scenario}\n"
        
        report += f"""
## Data Sources

"""
        for source in explanation.data_sources:
            report += f"- {source}\n"
        
        report += f"""
## Trust and Transparency

This explanation provides:
- ✅ Clear reasoning for the decision
- ✅ Agent contribution analysis
- ✅ Risk factor identification
- ✅ Uncertainty quantification
- ✅ Alternative scenario analysis
- ✅ Data source transparency

**Trust Score**: {self._calculate_trust_score(explanation):.1%}

---
*Report generated by TradingAgents Explainability Framework*
"""
        
        with open(output_path, 'w') as f:
            f.write(report)
        
        return report
    
    def _calculate_trust_score(self, explanation: DecisionExplanation) -> float:
        """Calculate overall trust score for the explanation."""
        trust_factors = []
        
        # Confidence factor
        confidence_scores = {ConfidenceLevel.HIGH: 0.9, ConfidenceLevel.MEDIUM: 0.6, ConfidenceLevel.LOW: 0.3}
        trust_factors.append(confidence_scores[explanation.confidence])
        
        # Uncertainty factor (inverse)
        trust_factors.append(1.0 - explanation.uncertainty_quantification)
        
        # Evidence quality factor
        evidence_score = min(len(explanation.supporting_evidence) / 10, 1.0)
        trust_factors.append(evidence_score)
        
        # Agent agreement factor
        if len(explanation.agent_contributions) > 1:
            contributions = list(explanation.agent_contributions.values())
            agreement_score = 1.0 - np.std(contributions)
            trust_factors.append(agreement_score)
        else:
            trust_factors.append(0.5)
        
        return np.mean(trust_factors)
    
    def export_explanations(self, output_path: str = None) -> str:
        """Export all explanations to JSON format."""
        if output_path is None:
            output_path = f"explanations_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        explanations_data = []
        for explanation in self.explanations:
            explanation_dict = asdict(explanation)
            # Convert datetime to string for JSON serialization
            explanation_dict['timestamp'] = explanation.timestamp.isoformat()
            explanations_data.append(explanation_dict)
        
        with open(output_path, 'w') as f:
            json.dump(explanations_data, f, indent=2)
        
        return output_path

def main():
    """Demo of explainability framework."""
    framework = ExplainabilityFramework()
    
    # Example usage
    agent_outputs = {
        'market_analyst': {'confidence': 'high', 'recommendation': 'buy'},
        'fundamentals_analyst': {'confidence': 'medium', 'recommendation': 'buy'},
        'risk_manager': {'confidence': 'high', 'recommendation': 'hold'}
    }
    
    market_data = {
        'volatility': 0.25,
        'price_change': 0.02,
        'volume': 1000000
    }
    
    explanation = framework.generate_decision_explanation(
        ticker="AAPL",
        final_decision="BUY",
        agent_outputs=agent_outputs,
        market_data=market_data
    )
    
    report = framework.generate_explainability_report(explanation)
    print("Explainability framework demo complete.")

if __name__ == "__main__":
    main()
