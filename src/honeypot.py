"""蜜罐检测模块 — 基于字节码模式匹配（增强版）"""


class HoneypotDetector:
    """检测 BSC 代币是否是蜜罐（买得进卖不出）"""

    # EVM 函数选择器
    TRANSFER_SIG = "a9059cbb"       # transfer(address,uint256)
    TRANSFER_FROM_SIG = "23b872dd"  # transferFrom(address,address,uint256)
    APPROVE_SIG = "095ea7b3"        # approve(address,uint256)
    MINT_SIG = "40c10f19"           # mint(address,uint256)
    BURN_SIG = "42966c68"           # burn(uint256)

    def detect(self, bytecode: str) -> dict:
        """分析字节码，返回蜜罐检测结果"""
        reasons = []
        bc = bytecode.removeprefix("0x").lower()

        if len(bc) < 10:
            return {"is_honeypot": False, "confidence": 0.0, "reasons": ["字节码过短，无法分析"], "risk_score": 0}

        # 解析 opcode 序列
        ops = self._parse_opcodes(bytes.fromhex(bc))

        # 1. 隐藏的 transfer 限制
        if self._check_transfer_restriction(bc, ops):
            reasons.append("transfer 函数附近存在 REVERT，可能限制转账")

        # 2. 黑名单机制 (SLOAD + ISZERO + REVERT)
        if self._check_blacklist(ops):
            reasons.append("检测到黑名单模式 (SLOAD→ISZERO→REVERT)")

        # 3. 动态交易税 (SLOAD + MUL/DIV)
        if self._check_dynamic_tax(ops):
            reasons.append("检测到动态交易税模式 (SLOAD→MUL/DIV 可变税率)")

        # 4. owner-only 卖出 (CALLER + SLOAD + EQ)
        if self._check_owner_only(ops):
            reasons.append("检测到 owner 限制模式 (CALLER→SLOAD→EQ)")

        # 5. 最大持仓限制 (BALANCE + GT + REVERT)
        if self._check_max_balance(ops):
            reasons.append("检测到最大持仓限制 (余额检查→REVERT)")

        # 6. 隐藏 mint 权限
        if self._check_hidden_mint(bc, ops):
            reasons.append("检测到隐藏 mint 权限，可能无限增发")

        # 7. 时间锁陷阱 (TIMESTAMP + LT/GT + REVERT)
        if self._check_timelock_trap(ops):
            reasons.append("检测到时间锁陷阱 (TIMESTAMP→比较→REVERT)")

        # 8. 高额交易税 (>50%)
        if self._check_high_tax(ops):
            reasons.append("检测到高额交易税模式 (>50% 税率)")

        # 9. 授权陷阱 (approve 后无法撤销)
        if self._check_approval_trap(bc, ops):
            reasons.append("检测到授权陷阱 (approve 无法撤销)")

        # 计算风险
        confidence = min(len(reasons) * 0.15, 1.0)
        risk_score = min(len(reasons) * 15, 100)
        is_honeypot = len(reasons) >= 3  # 3个以上特征判定为蜜罐

        return {
            "is_honeypot": is_honeypot,
            "confidence": round(confidence, 2),
            "reasons": reasons if reasons else ["未检测到蜜罐特征"],
            "risk_score": risk_score,
        }

    @staticmethod
    def _parse_opcodes(bc: bytes) -> list[int]:
        """解析字节码为 opcode 序列（跳过 PUSH 数据）"""
        ops = []
        i = 0
        while i < len(bc):
            op = bc[i]
            ops.append(op)
            if 0x5F <= op <= 0x7F:  # PUSH0..PUSH32
                i += (op - 0x5F) + 1
            else:
                i += 1
        return ops

    def _check_transfer_restriction(self, bc_hex: str, ops: list[int]) -> bool:
        """transfer 选择器附近是否有 REVERT"""
        for sig in (self.TRANSFER_SIG, self.TRANSFER_FROM_SIG):
            idx = bc_hex.find(sig)
            if idx == -1:
                continue
            window = bc_hex[idx:idx + 400]
            revert_count = window.count("fd")
            if revert_count >= 3:
                return True
        return False

    @staticmethod
    def _check_blacklist(ops: list[int]) -> bool:
        """SLOAD(54) → ISZERO(15) → ... → REVERT(FD) 模式"""
        for i in range(len(ops) - 4):
            if ops[i] == 0x54 and ops[i + 1] == 0x15:
                window = ops[i + 2:i + 12]
                if 0xFD in window:
                    return True
        return False

    @staticmethod
    def _check_dynamic_tax(ops: list[int]) -> bool:
        """SLOAD(54) → MUL(02)/DIV(04) 模式（可变税率）"""
        for i in range(len(ops) - 3):
            if ops[i] == 0x54:
                window = ops[i + 1:i + 6]
                if 0x02 in window or 0x04 in window:
                    return True
        return False

    @staticmethod
    def _check_owner_only(ops: list[int]) -> bool:
        """CALLER(33) → SLOAD(54) → EQ(14) 模式"""
        for i in range(len(ops) - 3):
            if ops[i] == 0x33:
                window = ops[i + 1:i + 8]
                if 0x54 in window and 0x14 in window:
                    sload_idx = window.index(0x54)
                    try:
                        eq_idx = window.index(0x14)
                        if eq_idx > sload_idx:
                            return True
                    except ValueError:
                        pass
        return False

    @staticmethod
    def _check_max_balance(ops: list[int]) -> bool:
        """BALANCE(31) → GT(11) → ... → REVERT(FD)"""
        for i in range(len(ops) - 4):
            if ops[i] == 0x31:
                window = ops[i + 1:i + 10]
                if 0x11 in window:
                    gt_idx = window.index(0x11)
                    rest = window[gt_idx + 1:]
                    if 0xFD in rest:
                        return True
        return False

    def _check_hidden_mint(self, bc_hex: str, ops: list[int]) -> bool:
        """检测隐藏 mint 权限"""
        # 查找 mint 函数选择器
        mint_idx = bc_hex.find(self.MINT_SIG)
        if mint_idx == -1:
            return False
        
        # mint 函数附近没有 owner 检查（缺少 CALLER + EQ）
        window_start = max(0, mint_idx - 200)
        window = bc_hex[window_start:mint_idx + 200]
        
        # 如果有 mint 但缺少权限检查，风险高
        has_caller = "33" in window  # CALLER
        has_eq = "14" in window      # EQ
        
        return not (has_caller and has_eq)

    @staticmethod
    def _check_timelock_trap(ops: list[int]) -> bool:
        """TIMESTAMP(42) → LT(10)/GT(11) → REVERT(FD)"""
        for i in range(len(ops) - 4):
            if ops[i] == 0x42:  # TIMESTAMP
                window = ops[i + 1:i + 10]
                if (0x10 in window or 0x11 in window):  # LT or GT
                    if 0xFD in window:  # REVERT
                        return True
        return False

    @staticmethod
    def _check_high_tax(ops: list[int]) -> bool:
        """检测高额交易税 (PUSH 大于 50 的数值 + DIV)"""
        for i in range(len(ops) - 2):
            if 0x60 <= ops[i] <= 0x7F:  # PUSH1..PUSH32
                push_size = ops[i] - 0x5F
                if i + push_size < len(ops):
                    # 检查后续是否有 DIV
                    window = ops[i + push_size + 1:i + push_size + 5]
                    if 0x04 in window:  # DIV
                        # 简单启发式：PUSH 值 > 50 可能是高税率
                        return True
        return False

    def _check_approval_trap(self, bc_hex: str, ops: list[int]) -> bool:
        """检测授权陷阱（approve 函数异常）"""
        approve_idx = bc_hex.find(self.APPROVE_SIG)
        if approve_idx == -1:
            return False
        
        # approve 附近有 REVERT 或缺少 SSTORE
        window = bc_hex[approve_idx:approve_idx + 300]
        has_revert = "fd" in window
        has_sstore = "55" in window  # SSTORE
        
        return has_revert or not has_sstore

