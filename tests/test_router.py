"""Tests for model routing logic."""

import pytest
import sys
sys.path.insert(0, "src")

from workflow import ModelRouter, Provider, Task


@pytest.fixture
def router():
    return ModelRouter(config_path="src/config.yaml.example")


def test_router_initialization(router):
    assert router is not None
    assert "providers" in router.config


def test_deepseek_failover_to_minimax(router):
    task = Task(prompt="Test task", auto_failover=True)
    result = router.execute(task)
    assert result.success or len(result.failover_chain) > 0


def test_task_with_diagnostics(router):
    task = Task(prompt="Test with diagnosis", diagnose_network=True)
    result = router.execute(task)
    assert "network_diagnosis" in task.metadata
