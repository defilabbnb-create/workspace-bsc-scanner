"""
ABI Decoder for BSC Smart Contract Bytecode Analysis.

Extracts function selectors from bytecode and identifies contract standards.
"""

import re
from typing import Optional


class AbiDecoder:
    """Decode function selectors from contract bytecode."""

    # Common function signatures (ERC20, ERC721, ERC1155, and more)
    FUNCTION_SIGNATURES: dict[str, str] = {
        # ERC20
        "a9059cbb": "transfer(address,uint256)",
        "095ea7b3": "approve(address,uint256)",
        "70a08231": "balanceOf(address)",
        "dd62ed3e": "allowance(address,address)",
        "18160ddd": "totalSupply()",
        "06fdde03": "name()",
        "095ea7b3": "approve(address,uint256)",
        "313ce567": "decimals()",
        "95d89b41": "symbol()",
        # ERC721
        "23b872dd": "transferFrom(address,address,uint256)",
        "42842e0e": "safeTransferFrom(address,address,uint256)",
        "6352211e": "ownerOf(uint256)",
        "a22cb465": "setApprovalForAll(address,bool)",
        "e985e9c5": "getApproved(uint256)",
        "081812fc": "approve(address,uint256)",
        "f242432a": "safeMint(address,uint256)",
        # ERC1155
        "f242432a": "safeTransferFrom(address,address,uint256,uint256,bytes)",
        "23b872dd": "safeBatchTransferFrom(address,address,uint256[],uint256[],bytes)",
        "00fdd58e": "balanceOf(address,uint256)",
        "e985e9c5": "balanceOfBatch(address[],uint256[])",
        "4e1273f4": "setApprovalForAll(address,bool)",
        "9a2fc4a9": "isApprovedForAll(address,address)",
        "00ffc0d3": "uri(uint256)",
        "d95b8f75": "mint(address,uint256,uint256,bytes)",
        # Governance/Owner
        "715018a6": "renounceOwnership()",
        "f2fde38b": "transferOwnership(address)",
        "8da5cb5b": "owner()",
        "c87b56dd": "getOwner()",
        # Mint/Burn
        "40c10f19": "mint(address,uint256)",
        "a0712d68": "mint(uint256)",
        "5c975abb": "pause()",
        "5c975abb": "unpause()",
        "3f4ba83a": "pause()",
        "8456cb59": "unpause()",
        # Common
        "313ce567": "decimals()",
        "7ecebe00": "balanceOf(address)",
        "13af4035": "increment()",
        "f8b7cb1d": "decrement()",
        "c39cbec9": "withdraw(uint256)",
        "2e1a7d4d": "withdraw(uint256)",
        "d0e30db0": "deposit()",
        "0902f1ac": "getReserves()",
        "16a25a17": "swap(uint256,uint256,address,bytes)",
        "791ac947": "swapExactTokensForTokens(uint256,uint256,address[],address,)",
        "38ed1739": "swapExactTokensForTokens(uint256,uint256,address[],address,)",
        "18cbafe5": "swapExactETHForTokens(uint256,address[],address,uint256)",
        "b6f9de95": "swapExactTokensForETH(uint256,uint256,address[],address)",
        "02751cec": "mint(address,uint256)",
        "27e235e6": "mint(address,uint256)",
    }

    # Proxy detection patterns
    PROXY_PATTERNS: list[str] = [
        "363d3d373d3d3d363d73",  # EIP-1967 proxy
        "3659cfe6",  # EIP-1967
        "36593637",  # Proxy
        "363d3d373d3d36",  # Clones
    ]

    # ERC standard interface selectors
    ERC20_SELECTORS: list[str] = ["a9059cbb", "095ea7b3", "70a08231", "dd62ed3e", "18160ddd"]
    ERC721_SELECTORS: list[str] = ["23b872dd", "6352211e", "a22cb465", "e985e9c5", "42842e0e"]
    ERC1155_SELECTORS: list[str] = ["00fdd58e", "e985e9c5", "4e1273f4", "f242432a"]

    def __init__(self) -> None:
        """Initialize the ABI decoder."""
        pass

    def decode_bytecode(self, bytecode: str) -> list[dict]:
        """
        Extract function selectors from bytecode.

        Args:
            bytecode: Contract bytecode (hex string, with or without 0x prefix)

        Returns:
            List of dictionaries with selector, function_signature, and offset.
        """
        # Normalize bytecode
        bytecode = bytecode.strip()
        if bytecode.startswith("0x"):
            bytecode = bytecode[2:]

        bytecode = bytecode.lower()
        selectors = []
        seen = set()

        # Extract 4-byte selectors from the first 1000 bytes (typical dispatch table)
        max_offset = min(2000, len(bytecode) - 8)

        for i in range(0, max_offset, 2):
            selector = bytecode[i : i + 8]
            if len(selector) == 8 and selector not in seen:
                seen.add(selector)
                if re.match(r"^[0-9a-f]{8}$", selector):
                    signature = self.lookup_selector(selector)
                    if signature:
                        selectors.append({
                            "selector": selector,
                            "function_signature": signature,
                            "offset": i // 2,
                        })

        return selectors

    def lookup_selector(self, selector: str) -> str:
        """
        Lookup function signature from selector.

        Args:
            selector: 4-byte selector (8 hex chars)

        Returns:
            Function signature or selector if unknown.
        """
        selector = selector.strip().lower()
        if selector.startswith("0x"):
            selector = selector[2:]

        return self.FUNCTION_SIGNATURES.get(selector, f"unknown({selector})")

    def is_proxy(self, bytecode: str) -> bool:
        """
        Detect if bytecode contains proxy patterns.

        Args:
            bytecode: Contract bytecode (hex string)

        Returns:
            True if proxy pattern detected.
        """
        bytecode = bytecode.strip().lower()
        if bytecode.startswith("0x"):
            bytecode = bytecode[2:]

        for pattern in self.PROXY_PATTERNS:
            if pattern in bytecode:
                return True

        return False

    def get_token_standard(self, bytecode: str) -> str:
        """
        Identify token standard from bytecode selectors.

        Args:
            bytecode: Contract bytecode (hex string)

        Returns:
            Token standard: ERC20, ERC721, ERC1155, or Unknown.
        """
        selectors = [s["selector"] for s in self.decode_bytecode(bytecode)]

        erc20_count = sum(1 for s in selectors if s in self.ERC20_SELECTORS)
        erc721_count = sum(1 for s in selectors if s in self.ERC721_SELECTORS)
        erc1155_count = sum(1 for s in selectors if s in self.ERC1155_SELECTORS)

        if erc1155_count >= 2:
            return "ERC1155"
        if erc721_count >= 2:
            return "ERC721"
        if erc20_count >= 2:
            return "ERC20"

        return "Unknown"