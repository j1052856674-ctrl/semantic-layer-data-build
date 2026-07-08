#!/usr/bin/env python3
"""更新 API.md 中的真实响应示例"""
import json
import urllib.request
import urllib.error
from pathlib import Path

BASE = "http://127.0.0.1:8000"

def get(path):
    try:
        with urllib.request.urlopen(f"{BASE}{path}") as resp:
            return json.loads(resp.read().decode('utf-8'))
    except Exception as e:
        return {"error": str(e)}

def post(path, data):
    try:
        req = urllib.request.Request(f"{BASE}{path}", data=json.dumps(data).encode(),
                                     headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req) as resp:
            return json.loads(resp.read().decode('utf-8'))
    except Exception as e:
        return {"error": str(e)}

# 获取真实响应
health = get("/api/v1/config/health")
rules = get("/api/v1/config/rules")
rule_single = get("/api/v1/config/rules/rule.eco.order_trade_success")
tables = get("/api/v1/config/tables")
table_single = get("/api/v1/config/tables/table.eco.order_detail")
ontologies = get("/api/v1/config/ontologies")
ontology_single = get("/api/v1/config/ontologies/ont.entity.order")
metrics = get("/api/v1/config/metrics")
sync_preview = post("/api/v1/config/sync/preview", ["rule.eco.order_trade_success"])
sync_dry = post("/api/v1/config/sync/dry-run", {})
query = get("/api/v1/query/search?q=order")

print("API responses collected")
print(f"Rules count: {rules.get('data', {}).get('total', 0)}")
print(f"Tables count: {tables.get('data', {}).get('total', 0)}")
print(f"Ontologies count: {ontologies.get('data', {}).get('total', 0)}")
print(f"Metrics count: {metrics.get('data', {}).get('total', 0)}")
