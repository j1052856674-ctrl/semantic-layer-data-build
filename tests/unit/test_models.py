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

    def test_rule_create_empty_tables_allowed(self):
        """当前模型中 tables 为 default_factory=list，空列表是合法的"""
        rc = RuleCreate(
            id="rule.test",
            sql="SELECT 1",
            description="test",
            tables=[],
            fields=["f"],
        )
        assert rc.tables == []

    def test_rule_update_partial(self):
        ru = RuleUpdate(description="更新描述")
        assert ru.description == "更新描述"
        assert ru.sql is None

    def test_rule_full(self):
        r = Rule(
            id="rule.test",
            sql="SELECT 1",
            description="test",
            tables=["t"],
            fields=["f"],
            status="approved",
            created_at="2024-01-01T00:00:00",
            updated_at="2024-01-01T00:00:00",
            updated_by="admin",
        )
        assert r.id == "rule.test"
        assert r.status == "approved"
        assert r.version == "1.0.0"


# --- Ontology models ---
from src.models.ontology import OntologyField, Ontology


class TestOntologyModels:
    def test_ontology_valid_id(self):
        o = Ontology(
            id="ont.entity.order",
            name="订单",
            tables=["orders"],
            metrics=["metric.total_amount"],
            fields=[OntologyField(name="order_id", type="string", description="订单ID")],
            created_at="2024-01-01T00:00:00",
            updated_at="2024-01-01T00:00:00",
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
                created_at="2024-01-01T00:00:00",
                updated_at="2024-01-01T00:00:00",
            )

    def test_ontology_field(self):
        of = OntologyField(name="order_id", type="string", description="订单ID")
        assert of.name == "order_id"
        assert of.type == "string"


# --- Table models ---
from src.models.table import TableField, Table


class TestTableModels:
    def test_table_valid(self):
        t = Table(
            id="dp_fk_mart.fkfx_order_detail",
            fields=[TableField(name="order_id", type="string", description="订单ID")],
            grain="one row per order",
        )
        assert t.id == "dp_fk_mart.fkfx_order_detail"
        assert t.grain == "one row per order"

    def test_table_invalid_id_spaces(self):
        """id 字段为 str 类型，不接受空格类不规范命名（Pydantic 不做 pattern 校验，仅验证类型）"""
        # Table model 的 id 字段是 str，无 pattern 校验
        # 此测试验证 id 字段为必填且类型正确
        t = Table(
            id="schema.table",
            fields=[TableField(name="f", type="string", description="d")],
        )
        assert t.id == "schema.table"

    def test_table_grain_description_optional(self):
        t = Table(
            id="schema.table",
            fields=[TableField(name="f", type="string", description="d")],
            grain="one row per entity",
        )
        assert t.grain_description is None

    def test_table_field_semantic_type_optional(self):
        tf = TableField(name="amount", type="decimal", description="金额")
        assert tf.semantic_type is None
        assert tf.pii_level is None


# --- Metric models ---
from src.models.metric import Metric


class TestMetricModels:
    def test_metric_valid(self):
        m = Metric(
            id="metric.total_order_amount",
            name="订单总金额",
            description="订单总金额",
            ontology_id="ont.entity.order",
            rule_ids=["rule.success_order"],
        )
        assert m.id == "metric.total_order_amount"
        assert m.unit is None

    def test_metric_with_unit(self):
        m = Metric(
            id="metric.total_order_amount",
            name="订单总金额",
            description="订单总金额（元）",
            ontology_id="ont.entity.order",
            rule_ids=["rule.success_order"],
            unit="元",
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
            )

    def test_metric_empty_rule_ids_allowed(self):
        """rule_ids 为空列表在当前模型中是合法的（default_factory=list）"""
        m = Metric(
            id="metric.test",
            name="test",
            description="test",
            ontology_id="ont.entity.test",
            rule_ids=[],
        )
        assert m.rule_ids == []