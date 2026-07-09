"""采购询价智能体"""
from agents.base_agent import create_agent
from tools.procurement_tools import (
    get_replenishment_needs, get_all_suppliers, get_supplier_quotes, compare_quotes
)

def create_procurement_agent():
    return create_agent("procurement_persona.txt", ["procurement_rules.md"],
                        [get_replenishment_needs, get_all_suppliers, get_supplier_quotes, compare_quotes])
