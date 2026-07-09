"""来料对账智能体"""
from agents.base_agent import create_agent
from tools.reconciliation_tools import (
    get_reconciliation_summary, detect_discrepancies, get_material_reconciliation
)

def create_reconciliation_agent():
    return create_agent("reconciliation_persona.txt", ["reconciliation.md"],
                        [get_reconciliation_summary, detect_discrepancies, get_material_reconciliation])
