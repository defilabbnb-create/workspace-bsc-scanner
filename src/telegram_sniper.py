"""Telegram 风险告警模块（安全版兼容层）"""
import logging
import requests
from typing import Dict

log = logging.getLogger(__name__)


class TelegramSniper:
    """高风险合约实时告警，供 monitor 兼容调用"""

    def __init__(self, bot_token: str = None, chat_id: str = None):
        self.bot_token = bot_token or self._get_bot_token()
        self.chat_id = chat_id or self._get_chat_id()
        self.base_url = f"https://api.telegram.org/bot{self.bot_token}"

    def _get_bot_token(self) -> str:
        import os
        return os.getenv('TELEGRAM_BOT_TOKEN', '')

    def _get_chat_id(self) -> str:
        import os
        return os.getenv('TELEGRAM_CHAT_ID', '')

    def send_alert(self, alert_data: Dict) -> bool:
        if not self.bot_token or not self.chat_id:
            log.warning("Telegram 配置缺失，跳过推送")
            return False

        try:
            message = self._format_alert(alert_data)
            response = requests.post(
                f"{self.base_url}/sendMessage",
                json={
                    'chat_id': self.chat_id,
                    'text': message,
                    'parse_mode': 'Markdown',
                    'disable_web_page_preview': False,
                },
                timeout=10,
            )
            if response.status_code == 200:
                log.info("✅ Telegram 告警已发送: %s...", alert_data.get('address', 'unknown')[:10])
                return True
            log.error("❌ Telegram 发送失败: %s", response.text)
            return False
        except Exception as e:
            log.error("❌ Telegram 告警异常: %s", e)
            return False

    def _format_alert(self, data: Dict) -> str:
        address = data.get('address', 'unknown')
        category = data.get('category', 'unknown')
        risk_level = data.get('risk_level', 'UNKNOWN')
        summary = data.get('summary', '未知风险')
        dashboard_url = data.get('dashboard_url', '')

        risk_emoji = {
            'CRITICAL': '🔴',
            'HIGH': '🟠',
            'MEDIUM': '🟡',
            'LOW': '🟢',
        }.get(risk_level, '⚪')

        category_emoji = {
            'swap': '🔄',
            'lending': '💰',
            'bridge': '🌉',
            'staking': '🎯',
            'gamefi': '🎮',
            'custom_dapp': '⚙️',
        }.get(category, '❓')

        message = f"""
🚨 *HIGH-RISK DAPP DETECTED*

{risk_emoji} *Risk Level*: `{risk_level}`
{category_emoji} *DApp Type*: `{category.upper()}`

📍 *Contract*: `{address}`

🔍 *Analysis Summary*:
{summary}

⚠️ *Risk Factors*:
"""

        for risk in data.get('risks', [])[:5]:
            message += f"• {risk}\n"

        if dashboard_url:
            message += f"\n🔗 [View Dashboard]({dashboard_url})"

        from datetime import datetime, timezone
        timestamp = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')
        message += f"\n\n⏰ {timestamp}"
        return message

    def should_alert(self, analysis_result: Dict) -> bool:
        conditions = [
            (
                not analysis_result.get('is_opensource', True)
                and analysis_result.get('is_proxy', False)
                and analysis_result.get('upgrade_permission') == 'owner_can_upgrade'
            ),
            analysis_result.get('has_delegatecall', False),
            analysis_result.get('risk_level') in ('CRITICAL', 'HIGH'),
            analysis_result.get('category') == 'bridge',
        ]
        return any(conditions)

    def create_alert_data(self, analysis_result: Dict) -> Dict:
        address = analysis_result.get('address', 'unknown')
        category = analysis_result.get('category', 'unknown')
        summary = self._generate_summary(analysis_result)
        risks = self._extract_risks(analysis_result)
        dashboard_url = f"http://localhost:8502/?address={address}"
        return {
            'address': address,
            'category': category,
            'risk_level': analysis_result.get('risk_level', 'UNKNOWN'),
            'summary': summary,
            'risks': risks,
            'dashboard_url': dashboard_url,
        }

    def _generate_summary(self, result: Dict) -> str:
        category = result.get('category', 'unknown')
        is_opensource = result.get('is_opensource', True)
        is_proxy = result.get('is_proxy', False)
        summaries = {
            'swap': '未开源 DEX 合约，可能存在价格操纵风险',
            'lending': '未开源借贷协议，需警惕清算机制漏洞',
            'bridge': '⚠️ 跨链桥合约，存在单签升级风险',
            'staking': '质押合约，需检查奖励计算和提取逻辑',
            'gamefi': 'GameFi 合约，需验证随机数生成安全性',
        }
        base_summary = summaries.get(category, '未知类型 DApp')
        if is_proxy:
            base_summary += '，使用代理模式'
        if not is_opensource:
            base_summary += '，源码未开源'
        return base_summary

    def _extract_risks(self, result: Dict) -> list[str]:
        risks = []
        if not result.get('is_opensource', True):
            risks.append('❌ 源码未开源')
        if result.get('is_proxy', False):
            risks.append('🔄 使用代理模式')
            if result.get('upgrade_permission') == 'owner_can_upgrade':
                risks.append('⚠️ Owner 可单独升级合约')
        if result.get('has_delegatecall', False):
            risks.append('🚨 存在 DELEGATECALL 后门')
        if result.get('no_multisig', False):
            risks.append('⚠️ 缺少多签保护')
        if result.get('admin_can_withdraw', False):
            risks.append('💰 Admin 可直接提取资金')
        if result.get('price_manipulation_risk', False):
            risks.append('📊 易受价格操纵攻击')
        return risks


sniper = TelegramSniper()
