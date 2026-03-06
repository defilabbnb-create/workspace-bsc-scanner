"""
智能告警系统 - 去重 + 优先级 + 上下文增强
"""
import logging
import hashlib
from typing import Dict, List, Optional
from datetime import datetime, timedelta

log = logging.getLogger(__name__)


class SmartAlerter:
    """智能告警系统"""
    
    def __init__(self, cache_manager=None):
        self.cache = cache_manager
        self.alert_history = {}  # 内存中的告警历史
        self.dedup_window = timedelta(hours=24)
    
    def should_alert(self, finding: Dict) -> Optional[Dict]:
        """判断是否应该告警"""
        
        # 1. 去重检查
        if self._is_duplicate(finding):
            log.debug(f"告警去重: {finding.get('address', '?')[:10]}...")
            return None
        
        # 2. 优先级评分
        priority = self._calculate_priority(finding)
        
        if priority < 0.6:
            log.debug(f"优先级过低: {priority:.2f}")
            return None
        
        # 3. 上下文增强
        context = self._enrich_context(finding)
        
        # 4. 生成智能摘要
        summary = self._generate_summary(finding, context)
        
        # 5. 记录告警
        self._record_alert(finding)
        
        return {
            'alert': True,
            'priority': priority,
            'summary': summary,
            'context': context,
            'finding': finding
        }
    
    def _is_duplicate(self, finding: Dict) -> bool:
        """检查是否重复告警"""
        
        # 生成指纹（基于合约地址 + 漏洞类型）
        fingerprint = self._generate_fingerprint(finding)
        
        # 检查缓存
        if self.cache:
            cached = self.cache.get(f"alert:{fingerprint}")
            if cached:
                return True
        
        # 检查内存历史
        if fingerprint in self.alert_history:
            last_alert_time = self.alert_history[fingerprint]
            if datetime.now() - last_alert_time < self.dedup_window:
                return True
        
        return False
    
    def _generate_fingerprint(self, finding: Dict) -> str:
        """生成告警指纹"""
        address = finding.get('address', '')
        vuln_types = ','.join(
            sorted(v.get('type', '') for v in finding.get('vulnerabilities', []))
        )
        
        fingerprint_str = f"{address}:{vuln_types}"
        return hashlib.md5(fingerprint_str.encode()).hexdigest()
    
    def _calculate_priority(self, finding: Dict) -> float:
        """计算优先级（0-1）"""
        score = 0.0
        
        # 风险评分权重
        risk_score = finding.get('risk_score', 0)
        score += (risk_score / 100) * 0.4
        
        # 漏洞严重性权重
        vulnerabilities = finding.get('vulnerabilities', [])
        critical_count = sum(1 for v in vulnerabilities if v.get('severity') == 'critical')
        high_count = sum(1 for v in vulnerabilities if v.get('severity') == 'high')
        
        score += (critical_count * 0.3)
        score += (high_count * 0.15)
        
        # 合约余额权重（高余额 = 高优先级）
        balance = finding.get('balance_bnb', 0)
        if balance > 100:
            score += 0.2
        elif balance > 10:
            score += 0.1
        
        # ML 置信度权重
        ml_confidence = finding.get('ml_confidence', 0)
        score += ml_confidence * 0.15
        
        return min(1.0, score)
    
    def _enrich_context(self, finding: Dict) -> Dict:
        """上下文增强"""
        context = {}
        
        address = finding.get('address', '')
        
        # 1. 合约年龄（如果有区块信息）
        # 简化版本，实际应该查询链上数据
        context['contract_age'] = 'unknown'
        
        # 2. 相似合约检测
        context['similar_contracts'] = self._find_similar_contracts(finding)
        
        # 3. 历史告警统计
        context['historical_alerts'] = self._get_historical_stats(address)
        
        # 4. 风险标签
        context['risk_tags'] = self._generate_risk_tags(finding)
        
        return context
    
    def _find_similar_contracts(self, finding: Dict) -> List[str]:
        """查找相似合约"""
        # 简化版本，实际应该查询数据库
        return []
    
    def _get_historical_stats(self, address: str) -> Dict:
        """获取历史统计"""
        return {
            'total_alerts': 0,
            'last_alert': None
        }
    
    def _generate_risk_tags(self, finding: Dict) -> List[str]:
        """生成风险标签"""
        tags = []
        
        vulnerabilities = finding.get('vulnerabilities', [])
        
        # 根据漏洞类型生成标签
        vuln_types = set(v.get('type', '') for v in vulnerabilities)
        
        if 'reentrancy' in vuln_types:
            tags.append('🔄 重入攻击')
        if 'access_control' in vuln_types:
            tags.append('🔐 权限缺陷')
        if 'price_manipulation' in vuln_types:
            tags.append('💰 价格操纵')
        if 'honeypot' in vuln_types:
            tags.append('🍯 蜜罐合约')
        
        # 根据特征生成标签
        if not finding.get('source_code'):
            tags.append('🔒 未开源')
        
        if finding.get('balance_bnb', 0) > 100:
            tags.append('💎 高价值')
        
        return tags
    
    def _generate_summary(self, finding: Dict, context: Dict) -> str:
        """生成智能摘要"""
        address = finding.get('address', '?')
        risk_score = finding.get('risk_score', 0)
        risk_level = finding.get('risk_level', '?')
        
        vulnerabilities = finding.get('vulnerabilities', [])
        critical_count = sum(1 for v in vulnerabilities if v.get('severity') == 'critical')
        high_count = sum(1 for v in vulnerabilities if v.get('severity') == 'high')
        
        tags = ' '.join(context.get('risk_tags', []))
        
        summary = f"""🚨 高危合约检测

📍 地址: {address[:10]}...{address[-8:]}
📊 风险: {risk_score}/100 ({risk_level})
⚠️ 漏洞: 🔴{critical_count} 🟠{high_count}
🏷️ 标签: {tags}

"""
        
        # 添加主要漏洞描述
        if vulnerabilities:
            top_vuln = vulnerabilities[0]
            summary += f"💡 主要风险: {top_vuln.get('description', '')[:100]}"
        
        return summary
    
    def _record_alert(self, finding: Dict):
        """记录告警"""
        fingerprint = self._generate_fingerprint(finding)
        
        # 写入缓存
        if self.cache:
            self.cache.set(
                f"alert:{fingerprint}",
                {'timestamp': datetime.now().isoformat()},
                ttl=86400  # 24 小时
            )
        
        # 写入内存
        self.alert_history[fingerprint] = datetime.now()


# 集成到 Telegram 推送
def integrate_smart_alerter():
    """集成智能告警到 Telegram 推送"""
    from src.telegram_pusher import TelegramPusher
    from src.cache_manager import cache
    
    TelegramPusher._smart_alerter = SmartAlerter(cache)
    
    original_push = TelegramPusher.push
    
    def smart_push(self, report: dict) -> bool:
        """智能推送"""
        # 智能告警判断
        alert_decision = self._smart_alerter.should_alert(report)
        
        if not alert_decision:
            log.info("智能告警: 跳过推送（去重/优先级低）")
            return False
        
        # 使用增强后的摘要
        original_msg = self._format_message(report)
        enhanced_msg = alert_decision['summary']
        
        # 替换消息内容
        report['_enhanced_summary'] = enhanced_msg
        
        # 调用原始推送
        return original_push(self, report)
    
    TelegramPusher.push = smart_push
    log.info("✅ Telegram 推送已集成智能告警")
