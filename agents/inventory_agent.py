"""库存智能体"""
from agents.base_agent import create_agent
from tools.inventory_tools import (
    query_inventory_summary, get_material_detail, get_consumption_history,
    calc_safety_stock, find_slow_moving, get_inventory_health
)

def create_inventory_agent():
    tools = [
        query_inventory_summary, get_material_detail, get_consumption_history,
        calc_safety_stock, find_slow_moving, get_inventory_health
    ]
    return create_agent("inventory_persona.txt", ["safety_stock.md", "kpi_metrics.md"], tools)
