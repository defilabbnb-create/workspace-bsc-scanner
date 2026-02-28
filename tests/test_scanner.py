"""端到端测试 - Scanner 类的完整测试套件"""
import pytest
import json
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path
import tempfile
import os

from src.scanner import Scanner
from src.db import Database
from src.bsc_chain import BscChain
from src.static_analyzer import StaticAnalyzer
from src.ai_auditor import AIAuditor
from src.report import ReportGenerator


# 测试合约地址
TEST_CONTRACT_ADDRESS = "0x55d398326f99059fF775485246999027B3197955"
TEST_CONTRACT_WITH_SOURCE = "0xe9e7CEA3DedcA5984780Bafc599bD69ADd087D56"


class TestScannerInit:
    """Scanner 初始化测试"""
    
    def test_scanner_initialization(self):
        """Scanner 应该正确初始化所有模块"""
        scanner = Scanner()
        assert scanner.chain is not None
        assert scanner.static is not None
        assert scanner.ai is not None
        assert scanner.db is not None
        assert scanner._fp_rules is not None
    
    @patch("src.scanner.BscChain")
    @patch("src.scanner.StaticAnalyzer")
    @patch("src.scanner.AIAuditor")
    @patch("src.scanner.Database")
    def test_scanner_with_mocked_dependencies(self, mock_db, mock_ai, mock_static, mock_chain):
        """用 mock 测试 Scanner 初始化"""
        mock_db.return_value.get_false_positive_rules.return_value = ["rule1", "rule2"]
        scanner = Scanner()
        
        assert scanner.chain == mock_chain.return_value
        assert scanner.static == mock_static.return_value
        assert scanner.ai == mock_ai.return_value
        assert scanner.db == mock_db.return_value
        assert scanner._fp_rules == {"rule1", "rule2"}


class TestScannerScan:
    """Scanner.scan() 方法测试"""
    
    @patch("src.scanner.BscChain")
    @patch("src.scanner.Database")
    def test_scan_with_source_code(self, mock_db_class, mock_chain_class):
        """扫描有源码的合约"""
        # 设置 mock
        mock_chain = Mock()
        mock_db = Mock()
        mock_chain_class.return_value = mock_chain
        mock_db_class.return_value = mock_db
        
        mock_chain.get_contract_info.return_value = {
            "address": TEST_CONTRACT_WITH_SOURCE,
            "name": "TestToken",
            "source": """
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;
contract TestToken {
    function transfer(address to, uint256 amount) external {
        require(msg.sender != address(0));
        // ...
    }
}
""",
            "compiler": "v0.8.20",
            "proxy": "0",
            "balance_bnb": 1.5,
        }
        
        scanner = Scanner()
        report = scanner.scan(TEST_CONTRACT_WITH_SOURCE, use_ai=True, save=True)
        
        # 验证结果
        assert report["address"] == TEST_CONTRACT_WITH_SOURCE
        assert report["contract_name"] == "TestToken"
        assert report["risk_score"] >= 0
        assert report["risk_level"] in ["CRITICAL", "HIGH", "MEDIUM", "LOW", "SAFE"]
        assert report["total_findings"] >= 0
        assert "findings" in report
        assert report["scan_time"] is not None
        assert report["balance_bnb"] == 1.5
    
    @patch("src.scanner.BscChain")
    @patch("src.scanner.Database")
    def test_scan_with_bytecode_only(self, mock_db_class, mock_chain_class):
        """扫描只有字节码的合约"""
        mock_chain = Mock()
        mock_db = Mock()
        mock_chain_class.return_value = mock_chain
        mock_db_class.return_value = mock_db
        
        # 模拟字节码（包含 SELFDESTRUCT opcode 0xFF）
        bytecode_with_selfdestruct = "0x" + "6080604052" + "ff" + "60005260206000f3"
        
        mock_chain.get_contract_info.return_value = {
            "address": TEST_CONTRACT_ADDRESS,
            "name": "Unknown",
            "bytecode": bytecode_with_selfdestruct,
            "has_bytecode": True,
            "bytecode_size": 20,
            "balance_bnb": 0.0,
        }
        
        scanner = Scanner()
        report = scanner.scan(TEST_CONTRACT_ADDRESS, use_ai=True, save=True)
        
        assert report["address"] == TEST_CONTRACT_ADDRESS
        assert report["balance_bnb"] == 0.0
        assert report["total_findings"] >= 0
    
    @patch("src.scanner.BscChain")
    @patch("src.scanner.Database")
    def test_scan_without_ai(self, mock_db_class, mock_chain_class):
        """扫描合约时不使用 AI"""
        mock_chain = Mock()
        mock_db = Mock()
        mock_chain_class.return_value = mock_chain
        mock_db_class.return_value = mock_db
        
        mock_chain.get_contract_info.return_value = {
            "address": TEST_CONTRACT_ADDRESS,
            "name": "TestToken",
            "source": "contract TestToken {}",
            "balance_bnb": 1.0,
        }
        
        scanner = Scanner()
        report = scanner.scan(TEST_CONTRACT_ADDRESS, use_ai=False, save=True)
        
        assert report["address"] == TEST_CONTRACT_ADDRESS
    
    @patch("src.scanner.BscChain")
    @patch("src.scanner.Database")
    def test_scan_with_save_disabled(self, mock_db_class, mock_chain_class):
        """扫描合约时不保存"""
        mock_chain = Mock()
        mock_db = Mock()
        mock_chain_class.return_value = mock_chain
        mock_db_class.return_value = mock_db
        
        mock_chain.get_contract_info.return_value = {
            "address": TEST_CONTRACT_ADDRESS,
            "name": "TestToken",
            "source": "contract TestToken {}",
            "balance_bnb": 1.0,
        }
        
        scanner = Scanner()
        report = scanner.scan(TEST_CONTRACT_ADDRESS, use_ai=True, save=False)
        
        # save_scan 不应该被调用
        mock_db.save_scan.assert_not_called()
        assert "scan_id" not in report
    
    @patch("src.scanner.BscChain")
    @patch("src.scanner.Database")
    def test_scan_with_false_positive_filtering(self, mock_db_class, mock_chain_class):
        """测试误报过滤"""
        mock_chain = Mock()
        mock_db = Mock()
        mock_chain_class.return_value = mock_chain
        mock_db_class.return_value = mock_db
        
        # 设置高误报规则
        mock_db.get_false_positive_rules.return_value = ["test_rule1"]
        
        mock_chain.get_contract_info.return_value = {
            "address": TEST_CONTRACT_ADDRESS,
            "name": "TestToken",
            "source": "contract TestToken {}",
            "balance_bnb": 1.0,
        }
        
        scanner = Scanner()
        assert "test_rule1" in scanner._fp_rules
    
    @patch("src.scanner.BscChain")
    @patch("src.scanner.Database")
    def test_scan_normalization(self, mock_db_class, mock_chain_class):
        """测试地址标准化"""
        mock_chain = Mock()
        mock_db = Mock()
        mock_chain_class.return_value = mock_chain
        mock_db_class.return_value = mock_db
        
        # 大写字母地址
        uppercase_address = "0X55D398326F99059FF775485246999027B3197955"
        
        mock_chain.get_contract_info.return_value = {
            "address": uppercase_address,
            "name": "TestToken",
            "source": "contract TestToken {}",
            "balance_bnb": 1.0,
        }
        
        scanner = Scanner()
        report = scanner.scan(uppercase_address)
        
        # 地址应该被标准化为小写
        assert report["address"] == uppercase_address.lower()


class TestScannerScanBatch:
    """Scanner.scan_batch() 方法测试"""
    
    @patch("src.scanner.BscChain")
    @patch("src.scanner.Database")
    def test_scan_batch_success(self, mock_db_class, mock_chain_class):
        """批量扫描成功"""
        mock_chain = Mock()
        mock_db = Mock()
        mock_chain_class.return_value = mock_chain
        mock_db_class.return_value = mock_db
        
        mock_chain.get_contract_info.return_value = {
            "address": TEST_CONTRACT_ADDRESS,
            "name": "TestToken",
            "source": "contract TestToken {}",
            "balance_bnb": 1.0,
        }
        
        scanner = Scanner()
        addresses = [TEST_CONTRACT_ADDRESS, TEST_CONTRACT_WITH_SOURCE]
        results = scanner.scan_batch(addresses, use_ai=True)
        
        assert len(results) == 2
        for result in results:
            assert "address" in result
            assert "risk_score" in result
    
    @patch("src.scanner.BscChain")
    @patch("src.scanner.Database")
    def test_scan_batch_with_errors(self, mock_db_class, mock_chain_class):
        """批量扫描包含错误"""
        mock_chain = Mock()
        mock_db = Mock()
        mock_chain_class.return_value = mock_chain
        mock_db_class.return_value = mock_db
        
        # 第一个调用成功，第二个失败
        mock_chain.get_contract_info.side_effect = [
            {"address": TEST_CONTRACT_ADDRESS, "name": "TestToken", "source": "contract T {}"},
            Exception("RPC failed"),
        ]
        
        scanner = Scanner()
        addresses = [TEST_CONTRACT_ADDRESS, TEST_CONTRACT_WITH_SOURCE]
        results = scanner.scan_batch(addresses, use_ai=True)
        
        assert len(results) == 2
        assert results[0]["address"] == TEST_CONTRACT_ADDRESS
        assert results[1]["address"] == TEST_CONTRACT_WITH_SOURCE
        assert results[1]["error"] == "RPC failed"


class TestScannerLeaderboard:
    """Scanner.get_leaderboard() 方法测试"""
    
    @patch("src.scanner.BscChain")
    @patch("src.scanner.Database")
    def test_get_leaderboard(self, mock_db_class, mock_chain_class):
        """获取风险排行榜"""
        mock_db = Mock()
        mock_db_class.return_value = mock_db
        
        mock_db.get_leaderboard.return_value = [
            {"address": "0x1", "risk_score": 100},
            {"address": "0x2", "risk_score": 50},
        ]
        
        scanner = Scanner()
        leaderboard = scanner.get_leaderboard(limit=10)
        
        assert len(leaderboard) == 2
        assert leaderboard[0]["address"] == "0x1"
        assert leaderboard[1]["address"] == "0x2"


class TestReportGeneration:
    """报告生成测试"""
    
    def test_report_generator(self):
        """测试 ReportGenerator"""
        findings = [
            {"rule_id": "test1", "severity": "critical", "description": "test1"},
            {"rule_id": "test2", "severity": "high", "description": "test2"},
        ]
        contract_info = {
            "name": "TestToken",
            "compiler": "v0.8.20",
            "proxy": "0",
        }
        
        report = ReportGenerator.generate(TEST_CONTRACT_ADDRESS, contract_info, findings)
        
        assert report["address"] == TEST_CONTRACT_ADDRESS
        assert report["contract_name"] == "TestToken"
        assert report["risk_score"] == 40  # 1*25 + 1*15 = 40
        assert report["risk_level"] == "MEDIUM"
        assert report["total_findings"] == 2
        assert report["summary"]["critical"] == 1
        assert report["summary"]["high"] == 1
    
    def test_report_to_markdown(self):
        """测试转 Markdown"""
        report = {
            "address": TEST_CONTRACT_ADDRESS,
            "contract_name": "TestToken",
            "compiler": "v0.8.20",
            "is_proxy": False,
            "risk_score": 50,
            "risk_level": "HIGH",
            "scan_time": "2024-01-01T00:00:00Z",
            "summary": {"critical": 1, "high": 2, "medium": 3, "low": 4, "informational": 5},
            "total_findings": 15,
            "findings": [
                {"rule_id": "test1", "severity": "critical", "description": "test1"},
            ],
        }
        
        markdown = ReportGenerator.to_markdown(report)
        
        assert "BSC 合约安全扫描报告" in markdown
        assert TEST_CONTRACT_ADDRESS in markdown
        assert "TestToken" in markdown
        assert "50" in markdown
        assert "HIGH" in markdown
    
    def test_report_to_json(self):
        """测试转 JSON"""
        report = {
            "address": TEST_CONTRACT_ADDRESS,
            "risk_score": 50,
            "risk_level": "HIGH",
        }
        
        json_str = ReportGenerator.to_json(report)
        data = json.loads(json_str)
        
        assert data["address"] == TEST_CONTRACT_ADDRESS
        assert data["risk_score"] == 50


class TestDatabaseIntegration:
    """数据库集成测试"""
    
    @patch("src.scanner.BscChain")
    @patch("src.scanner.Database")
    def test_save_scan_to_database(self, mock_db_class, mock_chain_class):
        """测试保存到数据库"""
        mock_db = Mock()
        mock_db_class.return_value = mock_db
        
        mock_db.get_false_positive_rules.return_value = []
        
        mock_chain = Mock()
        mock_chain_class.return_value = mock_chain
        mock_chain.get_contract_info.return_value = {
            "address": TEST_CONTRACT_ADDRESS,
            "name": "TestToken",
            "source": "contract TestToken {}",
            "balance_bnb": 1.0,
        }
        
        scanner = Scanner()
        report = scanner.scan(TEST_CONTRACT_ADDRESS, save=True)
        
        mock_db.save_scan.assert_called_once()
        assert "scan_id" in report
    
    def test_database_get_stats(self):
        """测试获取统计数据"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            db = Database(str(db_path))
            
            stats = db.get_stats()
            
            assert "total" in stats
            assert "high_risk" in stats
            assert "avg_risk" in stats
            assert "risk_dist" in stats
            assert "trend" in stats


class TestAddressHandling:
    """地址处理测试"""
    
    @patch("src.scanner.BscChain")
    @patch("src.scanner.Database")
    def test_address_whitespace_trimming(self, mock_db_class, mock_chain_class):
        """测试地址空格处理"""
        mock_db_class.return_value.get_false_positive_rules.return_value = []
        
        mock_chain = Mock()
        mock_chain_class.return_value = mock_chain
        mock_chain.get_contract_info.return_value = {
            "address": TEST_CONTRACT_ADDRESS,
            "name": "TestToken",
            "source": "contract T {}",
            "balance_bnb": 1.0,
        }
        
        scanner = Scanner()
        report = scanner.scan("  " + TEST_CONTRACT_ADDRESS + "  ")
        
        assert report["address"] == TEST_CONTRACT_ADDRESS