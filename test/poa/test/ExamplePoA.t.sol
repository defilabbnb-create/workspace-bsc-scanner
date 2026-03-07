// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

import {Test} from "forge-std/Test.sol";
import {console} from "forge-std/console.sol";

contract ExamplePoA is Test {
    address constant TARGET = 0x1234567890123456789012345678901234567890;
    address attacker;
    
    function setUp() public {
        // Fork BSC 主网
        vm.createSelectFork("https://bsc-dataseed.binance.org/");
        
        // 设置攻击者
        attacker = address(0xDEAD);
        vm.deal(attacker, 100 ether);
        
        console.log("=== PoA Setup ===");
        console.log("Target:", TARGET);
        console.log("Attacker:", attacker);
        console.log("Block:", block.number);
    }
    
    function testExploit() public {
        vm.startPrank(attacker);
        
        uint256 balanceBefore = attacker.balance;
        console.log("Balance Before:", balanceBefore);
        
        // 模拟攻击（这里只是示例）
        // 实际攻击逻辑由 122B 生成
        
        uint256 balanceAfter = attacker.balance;
        console.log("Balance After:", balanceAfter);
        
        uint256 profit = balanceAfter - balanceBefore;
        console.log("Profit:", profit);
        
        // 注意：这是示例，实际测试会失败（profit = 0）
        // assertGt(profit, 0, "Attack failed");
        
        vm.stopPrank();
    }
}
