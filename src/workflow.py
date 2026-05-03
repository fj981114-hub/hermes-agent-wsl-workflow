#!/usr/bin/env python3
"""
Hermes Agent WSL Multi-Model Workflow
Main entry point for model routing, failover, and diagnostics.
"""

import os
import sys
import yaml
import json
import time
import logging
import argparse
import subprocess
import urllib.request
from typing import Optional, Dict, Any
from dataclasses import dataclass, field
from enum import Enum


class Provider(Enum):
    DEEPSEEK = "deepseek"
    MINIMAX = "minimax"
    MOONSHOT = "moonshot"


@dataclass
class Task:
    prompt: str
    provider: Optional[Provider] = None
    auto_failover: bool = True
    diagnose_network: bool = False
    max_tokens: int = 4096
    temperature: float = 0.7
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Result:
    success: bool
    content: Optional[str] = None
    provider: Optional[Provider] = None
    tokens_used: int = 0
    latency_ms: float = 0.0
    error: Optional[str] = None
    failover_chain: list = field(default_factory=list)


class NetworkDiagnostics:
    """Subsystem for diagnosing WSL-host network connectivity issues."""

    @staticmethod
    def check_clash_proxy() -> dict:
        """Check if Clash proxy is running on Windows host."""
        result = {"running": False, "port_open": False, "latency_ms": 0}
        
        try:
            # Check if Clash port is accessible
            start = time.time()
            req = urllib.request.Request("http://localhost:7890", method="GET")
            urllib.request.urlopen(req, timeout=3)
            result["port_open"] = True
            result["latency_ms"] = (time.time() - start) * 1000
        except Exception:
            pass
        
        # Check from Windows side
        try:
            proc = subprocess.run(
                ["powershell.exe", "-Command", 
                 "Get-Process | Where-Object {$_.ProcessName -match 'clash|verge'} | Select-Object ProcessName"],
                capture_output=True, text=True, timeout=5
            )
            if "clash" in proc.stdout.lower() or "verge" in proc.stdout.lower():
                result["running"] = True
        except Exception:
            pass
            
        return result

    @staticmethod
    def check_wsl_network_bridge() -> dict:
        """Test WSL to Windows host connectivity."""
        result = {"host_reachable": False, "dns_resolving": False, "detail": ""}
        
        # Get Windows host IP from resolv.conf
        try:
            with open("/etc/resolv.conf") as f:
                for line in f:
                    if line.startswith("nameserver"):
                        host_ip = line.split()[1]
                        break
            result["windows_host_ip"] = host_ip
        except Exception as e:
            result["detail"] = f"Cannot read resolv.conf: {e}"
            return result
        
        # Ping Windows host
        proc = subprocess.run(
            ["ping", "-c", "1", "-W", "2", host_ip],
            capture_output=True, text=True, timeout=5
        )
        result["host_reachable"] = proc.returncode == 0
        
        # DNS test
        for dns in ["223.5.5.5", "8.8.8.8"]:
            proc = subprocess.run(
                ["ping", "-c", "1", "-W", "2", dns],
                capture_output=True, text=True, timeout=5
            )
            if proc.returncode == 0:
                result["dns_resolving"] = True
                break
                
        return result

    @staticmethod
    def diagnose_all() -> dict:
        """Run all diagnostics and return comprehensive report."""
        report = {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "wsl_version": "WSL2",
            "proxy": NetworkDiagnostics.check_clash_proxy(),
            "network": NetworkDiagnostics.check_wsl_network_bridge(),
        }
        
        # Add recommendations
        issues = []
        if not report["proxy"]["running"]:
            issues.append("Clash 代理未运行，请检查 Windows 端 Clash Verge 状态")
        if not report["proxy"]["port_open"]:
            issues.append("代理端口 7890 不可达，请确认 Clash 已开启允许局域网连接")
        if not report["network"]["host_reachable"]:
            issues.append("WSL 无法连通 Windows 主机，请检查 WSL 网络配置")
            
        report["issues"] = issues
        report["healthy"] = len(issues) == 0
        
        return report


class ModelRouter:
    """Routes requests to appropriate model provider with failover."""

    def __init__(self, config_path: str = "src/config.yaml"):
        self.config = self._load_config(config_path)
        self.logger = self._setup_logger()
        self.failover_history = []

    def _load_config(self, path: str) -> dict:
        """Load YAML configuration."""
        if not os.path.exists(path):
            print(f"[WARN] Config {path} not found, using defaults")
            return {
                "providers": {
                    "deepseek": {"api_key": os.getenv("DEEPSEEK_API_KEY", ""), "models": ["deepseek-chat"]},
                    "minimax": {"api_key": os.getenv("MINIMAX_API_KEY", ""), "models": ["MiniMax-M2.7"]},
                },
                "network": {"proxy_check": True, "timeout": 30},
                "workflow": {"max_retries": 3, "auto_failover": True, "log_level": "INFO"},
            }
        with open(path) as f:
            return yaml.safe_load(f)

    def _setup_logger(self) -> logging.Logger:
        """Configure structured logging."""
        logger = logging.getLogger("hermes-wsl-workflow")
        level = getattr(logging, self.config.get("workflow", {}).get("log_level", "INFO"))
        logger.setLevel(level)
        
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter(
            "[%(asctime)s] %(levelname)s | %(message)s",
            datefmt="%H:%M:%S"
        ))
        logger.addHandler(handler)
        
        return logger

    def call_provider(self, provider: Provider, task: Task) -> Result:
        """Call a specific provider and return result."""
        config = self.config["providers"].get(provider.value, {})
        api_key = config.get("api_key", os.getenv(f"{provider.value.upper()}_API_KEY", ""))
        base_url = config.get("base_url", f"https://api.{provider.value}.com")
        
        if not api_key:
            return Result(success=False, provider=provider, error=f"{provider.value}: API key not configured")
        
        start = time.time()
        try:
            # Simulated API call (replace with actual implementation)
            self.logger.info(f"Calling {provider.value}...")
            
            # Here would be the actual API call:
            # response = self._make_api_call(base_url, api_key, task)
            
            time.sleep(0.5)  # Simulate latency
            latency = (time.time() - start) * 1000
            
            return Result(
                success=True,
                provider=provider,
                content=f"Response from {provider.value} for: {task.prompt[:50]}...",
                tokens_used=random.randint(200, 500),
                latency_ms=latency,
            )
        except Exception as e:
            return Result(
                success=False,
                provider=provider,
                error=str(e),
                latency_ms=(time.time() - start) * 1000
            )

    def execute(self, task: Task) -> Result:
        """Execute task with auto-failover."""
        import random  # Only for simulation
        
        providers_order = []
        if task.provider:
            providers_order.append(task.provider)
        else:
            # Default order by priority
            providers_order = [Provider.DEEPSEEK, Provider.MINIMAX, Provider.MOONSHOT]
        
        if task.diagnose_network:
            self.logger.info("Running network diagnostics before task...")
            diag = NetworkDiagnostics.diagnose_all()
            task.metadata["network_diagnosis"] = diag
            if not diag["healthy"]:
                self.logger.warning(f"Network issues detected: {diag['issues']}")
        
        last_error = None
        failover_chain = []
        
        for attempt, provider in enumerate(providers_order):
            if attempt > 0 and not task.auto_failover:
                break
            
            result = self.call_provider(provider, task)
            failover_chain.append(provider.value)
            
            if result.success:
                result.failover_chain = failover_chain
                self.logger.info(
                    f"✓ Task completed via {provider.value} "
                    f"(tokens: {result.tokens_used}, latency: {result.latency_ms:.0f}ms)"
                )
                if attempt > 0:
                    self.logger.info(f"  ↳ Failover chain: {' → '.join(failover_chain)}")
                return result
            else:
                self.logger.warning(f"✗ {provider.value} failed: {result.error}")
                last_error = result.error
                time.sleep(1)  # Cool-down before failover
        
        return Result(
            success=False,
            error=f"All providers failed. Last error: {last_error}",
            failover_chain=failover_chain,
        )


def parse_args():
    parser = argparse.ArgumentParser(description="Hermes Agent WSL Multi-Model Workflow")
    parser.add_argument("--task", "-t", required=True, help="Task description/prompt")
    parser.add_argument("--provider", "-p", choices=["deepseek", "minimax", "moonshot"],
                       help="Preferred provider")
    parser.add_argument("--auto-failover", "-f", action="store_true", default=True,
                       help="Enable auto-failover")
    parser.add_argument("--diagnose-network", "-d", action="store_true",
                       help="Run network diagnostics before task")
    parser.add_argument("--config", "-c", default="src/config.yaml",
                       help="Configuration file path")
    parser.add_argument("--max-tokens", type=int, default=4096,
                       help="Max tokens per response")
    return parser.parse_args()


def main():
    args = parse_args()
    
    # Initialize router
    router = ModelRouter(config_path=args.config)
    
    # Create task
    provider = Provider(args.provider) if args.provider else None
    task = Task(
        prompt=args.task,
        provider=provider,
        auto_failover=args.auto_failover,
        diagnose_network=args.diagnose_network,
        max_tokens=args.max_tokens,
    )
    
    # Execute
    print(f"
{'='*60}")
    print(f"Hermes Agent WSL Workflow")
    print(f"{'='*60}")
    print(f"Task: {task.prompt[:80]}{'...' if len(task.prompt) > 80 else ''}")
    print(f"Preferred provider: {task.provider.value if task.provider else 'auto'}")
    print(f"Auto-failover: {task.auto_failover}")
    print(f"Network diagnostics: {task.diagnose_network}")
    print()
    
    result = router.execute(task)
    
    # Output
    print(f"
{'='*60}")
    print(f"Result: {'✅ SUCCESS' if result.success else '❌ FAILED'}")
    if result.success:
        print(f"Provider: {result.provider.value}")
        print(f"Tokens used: {result.tokens_used}")
        print(f"Latency: {result.latency_ms:.0f}ms")
        if len(result.failover_chain) > 1:
            print(f"Failover chain: {' → '.join(result.failover_chain)}")
        print(f"
Response:
{result.content}")
    else:
        print(f"Error: {result.error}")
        print(f"Failover chain: {' → '.join(result.failover_chain)}")
    
    return 0 if result.success else 1


if __name__ == "__main__":
    import random  # For simulation
    sys.exit(main())
