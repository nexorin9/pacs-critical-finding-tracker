"""
NLP 危急表述抽取引擎
"""
from .critical_finder import CriticalFinder
from .critical_terms import CRITICAL_TERMS, CRITICAL_TERM_WEIGHTS

__all__ = ['CriticalFinder', 'CRITICAL_TERMS', 'CRITICAL_TERM_WEIGHTS']