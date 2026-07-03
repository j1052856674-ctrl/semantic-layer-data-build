"""
Tests for Pydantic models and error codes (Task 2).
"""
import pytest
from datetime import datetime
from pydantic import ValidationError as PydanticValidationError

# --- Error classes ---
from src.utils.errors import (
    AppError,
    BadRequestError,
    ValidationError,
    NotFoundError,
    ConflictError,
    DegradedResponse,
)


class TestErrorClasses:
    def test_bad_request_default(self):
        err = BadRequestError()
        assert err.status_code == 400
        assert err.code == "BAD_REQUEST"
        detail = err.detail if hasattr(err, "detail") else None
        assert detail["message"] == "参数错误"

    def test_bad_request_custom(self):
        err = BadRequestError(message="自定义错误", details={"field": "name"})
        assert err.status_code == 400
        assert err.detail["message"] == "自定义错误"
        assert err.detail["details"] == {"field": "name"}

    def test_validation_error(self):
        err = ValidationError(message="校验失败: 字段缺失")
        assert err.status_code == 422
        assert err.code == "VALIDATION_ERROR"

    def test_not_found(self):
        err = NotFoundError(message="Rule 不存在")
        assert err.status_code == 404
        assert err.code == "NOT_FOUND"

    def test_conflict(self):
        err = ConflictError(message="资源冲突: 重复ID")
        assert err.status_code == 409
        assert err.code == "CONFLICT"

    def test_degraded_response(self):
        err = DegradedResponse(message="服务降级", data={"fallback": True})
        assert err.status_code == 200
        assert err.code == "DEGRADED"
        # data should be passed as details
        assert err.detail["details"] == {"fallback": True}

    def test_app_error_inheritance(self):
        err = BadRequestError()
        assert isinstance(err, AppError)
        assert isinstance(err, Exception)


# --- Common models ---
from src.models.common import PaginationParams, PaginatedResponse, APIResponse


class TestCommonModels:
    def test_pagination_defaults(self):
        p = PaginationParams()
        assert p.page == 1
        assert p.page_size == 20

    def test_pagination_validation(self):
        with pytest.raises(PydanticValidationError):
            PaginationParams(page=0)
        with pytest.raises(PydanticValidationError):
            PaginationParams(page_size=0)
        with pytest.raises(PydanticValidationError):
            PaginationParams(page_size=101)

    def test_api_response_ok(self):
        resp = APIResponse(data={"key": "value"}, message="成功")
        assert resp.code == "OK"
        assert resp.data == {"key": "value"}
        assert resp.message == "成功"

    def test_api_response_default(self):
        resp = APIResponse()
        assert resp.code == "OK"
        assert resp.data is None
        assert resp.message is None

    def test_paginated_response(self):
        pr = PaginatedResponse(items=[1, 2, 3], total=100, page=1, page_size=20)
        assert pr.items == [1, 2, 3]
        assert pr.total == 100
        assert pr.page == 1
        assert pr.page_size == 20


# --- Rule models ---
from src.models.rule import RuleBase, RuleCreate, RuleUpdate, Rule


class TestRuleModels:
    def test_rule_create_valid(self):
        rc = RuleCreate(
            id="rule.success_order",
            sql="SELECT * FROM orders WHERE status = 'success'",
            description="成功订单规则",
            tables=["orders"],
            fields=["order_id", "status"],
        )
        assert rc.id == "rule.success_order"
        assert rc.status == "draft"

    def test_rule_create_invalid_id(self):
        with pytest.raises(PydanticValidationError):
            RuleCreate(
                id="invalid-id",  # doesn't match pattern
                sql="SELECT 1",
                description="test",
                tables=["t"],
                fields=["f"],
            )

    def test_rule_create_invalid_status(self):
        with pytest.raises(PydanticValidationError):
            RuleCreate(
                id="rule.test",
                sql="SELECT 1",
                description="test",
                tables=["t"],
                fields=["f"],
                status="invalid_status",
            )

    def test_rule_create_empty_tables(self):
        with pytest.raises(PydanticValidationError):
            RuleCreate(
                id="rule.test",
                sql="SELECT 1",
                description="test",
                tables=[],
                fields=["f"],
            )

    def test_rule_update_partial(self):
        ru = RuleUpdate(description="更新描述")
        assert ru.description == "更新描述"
        assert ru.sql is None

    def test_rule_full(self):
        now = datetime.now()
        r = Rule(
            id="rule.test",
            sql="SELECT 1",
            description="test",
            tables=["t"],
            fields=["f"],
            status="approved",
            created_at=now,
            updated_at=now,
            updated_by="admin",
        )
        assert r.id == "rule.test"
        assert r.status == "approved"
        assert r.version == "1.0.0"


# --- Ontology models ---
from src.models.ontology import OntologyField, Ontology


class TestOntologyModels:
    def test_ontology_valid_id(self):
        now = datetime.now()
        o = Ontology(
            id="ont.entity.order",
            name="订单",
            tables=["orders"],
            metrics=["metric.total_amount"],
            fields=[OntologyField(name="order_id", type="string", description="订单ID")],
            created_at=now,
            updated_at=now,
        )
        assert o.id == "ont.entity.order"
        assert o.type == "Entity"

    def test_ontology_invalid_id(self):
        with pytest.raises(PydanticValidationError):
            Ontology(
                id="invalid",  # doesn't match ont.X.Y pattern
                name="test",
                tables=["t"],
                metrics=["m"],
                fields=[OntologyField(name="f", type="string", description="d")],
                created_at=datetime.now(),
                updated_at=datetime.now(),
            )

    def test_ontology_field(self):
        of = OntologyField(name="order_id", type="string", description="订单ID")
        assert of.name == "order_id"
        assert of.type == "string"


# --- Table models ---
from src.models.table import TableField, TableConfig


class TestTableModels:
    def test_table_config_valid(self):
        now = datetime.now()
        tc = TableConfig(
            name="dp_fk_mart.fkfx_order_detail",
            ontology="ont.entity.order",
            fields=[TableField(name="order_id", type="string", description="订单ID")],
            grain="one row per order",
            created_at=now,
            updated_at=now,
        )
        assert tc.name == "dp_fk_mart.fkfx_order_detail"

    def test_table_config_invalid_name(self):
        with pytest.raises(PydanticValidationError):
            TableConfig(
                name="invalid name",  # spaces not allowed
                ontology="ont.entity.order",
                fields=[TableField(name="f", type="string", description="d")],
                grain="g",
                created_at=datetime.now(),
                updated_at=datetime.now(),
            )

    def test_table_config_grain_description_optional(self):
        now = datetime.now()
        tc = TableConfig(
            name="schema.table",
            ontology="ont.entity.test",
            fields=[TableField(name="f", type="string", description="d")],
            grain="one row per entity",
            created_at=now,
            updated_at=now,
        )
        assert tc.grain_description is None


# --- Metric models ---
from src.models.metric import Metric


class TestMetricModels:
    def test_metric_valid(self):
        now = datetime.now()
        m = Metric(
            id="metric.total_order_amount",
            name="订单总金额",
            description="订单总金额",
            ontology_id="ont.entity.order",
            rule_ids=["rule.success_order"],
            created_at=now,
            updated_at=now,
        )
        assert m.id == "metric.total_order_amount"
        assert m.unit is None

    def test_metric_with_unit(self):
        now = datetime.now()
        m = Metric(
            id="metric.total_order_amount",
            name="订单总金额",
            description="订单总金额（元）",
            ontology_id="ont.entity.order",
            rule_ids=["rule.success_order"],
            unit="元",
            created_at=now,
            updated_at=now,
        )
        assert m.unit == "元"

    def test_metric_invalid_id(self):
        with pytest.raises(PydanticValidationError):
            Metric(
                id="invalid",
                name="test",
                description="test",
                ontology_id="ont.entity.test",
                rule_ids=["r"],
                created_at=datetime.now(),
                updated_at=datetime.now(),
            )

    def test_metric_empty_rule_ids(self):
        with pytest.raises(PydanticValidationError):
            Metric(
                id="metric.test",
                name="test",
                description="test",
                ontology_id="ont.entity.test",
                rule_ids=[],
                created_at=datetime.now(),
                updated_at=datetime.now(),
            )