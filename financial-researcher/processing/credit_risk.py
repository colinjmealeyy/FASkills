from dataclasses import dataclass, field
from typing import List, Optional
from .data_extractor import FinancialData

@dataclass
class CreditMetrics:
    # Liquidity
    current_ratio: float = 0.0
    quick_ratio: float = 0.0
    cash_ratio: float = 0.0
    
    # Solvency
    debt_to_ebitda: float = 0.0
    net_debt_to_ebitda: float = 0.0
    debt_to_equity: float = 0.0
    interest_coverage_ratio: float = 0.0
    
    # Rating
    synthetic_rating: str = "N/A"
    rating_score: float = 0.0 # Numeric representation for sorting/scoring
    
    # Interpretation
    flags: List[str] = field(default_factory=list)

def calculate_credit_metrics(
    current: FinancialData, 
    prev: Optional[FinancialData] = None,
    market_cap: float = 0.0
) -> CreditMetrics:
    """
    Calculates credit risk metrics, solvency ratios, and a synthetic credit rating.
    """
    metrics = CreditMetrics()
    flags = []
    
    # --- Liquidity Ratios ---
    if current.current_liabilities > 0:
        metrics.current_ratio = current.current_assets / current.current_liabilities
        # Quick Ratio: (Current Assets - Inventory) / Current Liabilities
        metrics.quick_ratio = (current.current_assets - current.inventory) / current.current_liabilities
        metrics.cash_ratio = current.cash / current.current_liabilities
    
    # Flags for Liquidity
    if metrics.current_ratio < 1.0:
        flags.append("Liquidity Warning: Current Ratio < 1.0")
    if metrics.quick_ratio < 0.8:
        flags.append("Liquidity Warning: Quick Ratio < 0.8")

    # --- Solvency Ratios ---
    # Debt to EBITDA
    if current.ebitda > 0:
        metrics.debt_to_ebitda = current.total_debt / current.ebitda
        net_debt = current.total_debt - current.cash
        metrics.net_debt_to_ebitda = net_debt / current.ebitda
    else:
        # Negative EBITDA implies high risk or N/A
        metrics.debt_to_ebitda = 99.9 # High value to indicate risk
        metrics.net_debt_to_ebitda = 99.9
        flags.append("Solvency Warning: Non-positive EBITDA")
        
    # Debt to Equity
    if current.shareholders_equity > 0:
        metrics.debt_to_equity = current.total_debt / current.shareholders_equity
    
    # Interest Coverage (EBIT / Interest Expense)
    # Using absolute value of interest expense just in case it's stored as negative
    interest = abs(current.interest_expense)
    if interest > 0:
        metrics.interest_coverage_ratio = current.ebit / interest
    else:
        # If no interest info, we can't calculate coverage properly. 
        # But if total_debt > 0 and interest is 0, it might be an data error.
        # If debt is 0, coverage is infinite (Safe).
        metrics.interest_coverage_ratio = 100.0 if current.total_debt == 0 else 0.0
    
    # Flags for Solvency
    if metrics.interest_coverage_ratio < 1.5 and interest > 0:
        flags.append("Solvency Critical: Interest Coverage < 1.5x")
    elif metrics.interest_coverage_ratio < 3.0 and interest > 0:
        flags.append("Solvency Warning: Interest Coverage < 3.0x")
        
    if metrics.net_debt_to_ebitda > 4.0:
        flags.append("Leverage Warning: Net Debt/EBITDA > 4.0x")

    # --- Synthetic Rating ---
    # Simplified mapping based on Damodaran's tables for large cap firms
    # Primarily based on Interest Coverage Ratio (ICR)
    ocr = metrics.interest_coverage_ratio
    
    rating = "N/A"
    score = 0.0
    
    if ocr > 8.5:
        rating = "AAA"
        score = 10.0
    elif ocr > 6.5:
        rating = "AA"
        score = 9.0
    elif ocr > 5.5:
        rating = "A+"
        score = 8.5
    elif ocr > 4.25:
        rating = "A"
        score = 8.0
    elif ocr > 3.0:
        rating = "A-"
        score = 7.5
    elif ocr > 2.5:
        rating = "BBB"
        score = 7.0
    elif ocr > 2.0: # Investment Grade Boundary typically around BBB- (2.0-2.5 range varies)
        rating = "BB+"
        score = 6.0
    elif ocr > 1.75:
        rating = "BB"
        score = 5.5
    elif ocr > 1.5:
        rating = "B+"
        score = 5.0
    elif ocr > 1.25:
        rating = "B"
        score = 4.0
    elif ocr > 0.8:
        rating = "B-"
        score = 3.0
    elif ocr > 0.65:
        rating = "CCC"
        score = 2.0
    elif ocr > 0.2:
        rating = "CC"
        score = 1.0
    else:
        rating = "D"
        score = 0.0
        
    metrics.synthetic_rating = rating
    metrics.rating_score = score
    metrics.flags = flags
    
    return metrics
