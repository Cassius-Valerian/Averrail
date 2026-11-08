
// SPDX-License-Identifier: MIT
pragma solidity 0.8.23;

import {Test} from "forge-std/Test.sol";

import {
    AllowedTargetsEnforcer
} from "../../src/enforcers/AllowedTargetsEnforcer.sol";

import {ModeCode} from "../../src/utils/Types.sol";

contract AVERRAILAllowedTargetsEnforcerTest is Test {
    AllowedTargetsEnforcer internal enforcer;

    address internal allowedTarget;
    address internal secondAllowedTarget;
    address internal disallowedTarget;

    function setUp() public {
        enforcer = new AllowedTargetsEnforcer();

        allowedTarget = address(0x1111);
        secondAllowedTarget = address(0x2222);
        disallowedTarget = address(0x3333);
    }

    function test_allowed_target_passes() public {
        bytes memory terms = abi.encodePacked(allowedTarget);

        enforcer.beforeHook(
            terms,
            bytes(""),
            _defaultMode(),
            _singleExecution(allowedTarget),
            bytes32(0),
            address(0),
            address(0)
        );
    }

    function test_second_allowed_target_passes() public {
        bytes memory terms = abi.encodePacked(
            allowedTarget,
            secondAllowedTarget
        );

        enforcer.beforeHook(
            terms,
            bytes(""),
            _defaultMode(),
            _singleExecution(secondAllowedTarget),
            bytes32(0),
            address(0),
            address(0)
        );
    }

    function test_disallowed_target_reverts() public {
        bytes memory terms = abi.encodePacked(allowedTarget);

        vm.expectRevert(
            abi.encodeWithSignature(
                "Error(string)",
                "AllowedTargetsEnforcer:target-address-not-allowed"
            )
        );

        enforcer.beforeHook(
            terms,
            bytes(""),
            _defaultMode(),
            _singleExecution(disallowedTarget),
            bytes32(0),
            address(0),
            address(0)
        );
    }

    function test_empty_terms_reverts() public {
        vm.expectRevert(
            abi.encodeWithSignature(
                "Error(string)",
                "AllowedTargetsEnforcer:invalid-terms-length"
            )
        );

        enforcer.beforeHook(
            bytes(""),
            bytes(""),
            _defaultMode(),
            _singleExecution(allowedTarget),
            bytes32(0),
            address(0),
            address(0)
        );
    }

    function test_malformed_terms_length_reverts() public {
        bytes memory malformedTerms = new bytes(19);

        vm.expectRevert(
            abi.encodeWithSignature(
                "Error(string)",
                "AllowedTargetsEnforcer:invalid-terms-length"
            )
        );

        enforcer.beforeHook(
            malformedTerms,
            bytes(""),
            _defaultMode(),
            _singleExecution(allowedTarget),
            bytes32(0),
            address(0),
            address(0)
        );
    }

    function test_batch_call_type_reverts() public {
        bytes memory terms = abi.encodePacked(allowedTarget);

        vm.expectRevert(
            abi.encodeWithSignature(
                "Error(string)",
                "CaveatEnforcer:invalid-call-type"
            )
        );

        enforcer.beforeHook(
            terms,
            bytes(""),
            _batchMode(),
            _singleExecution(allowedTarget),
            bytes32(0),
            address(0),
            address(0)
        );
    }

    function test_try_execution_mode_reverts() public {
        bytes memory terms = abi.encodePacked(allowedTarget);

        vm.expectRevert(
            abi.encodeWithSignature(
                "Error(string)",
                "CaveatEnforcer:invalid-execution-type"
            )
        );

        enforcer.beforeHook(
            terms,
            bytes(""),
            _tryMode(),
            _singleExecution(allowedTarget),
            bytes32(0),
            address(0),
            address(0)
        );
    }

    function _singleExecution(
        address target
    ) internal pure returns (bytes memory) {
        return abi.encodePacked(
            target,
            uint256(0),
            bytes4(0x12345678)
        );
    }

    function _defaultMode() internal pure returns (ModeCode) {
        return ModeCode.wrap(bytes32(0));
    }

    function _batchMode() internal pure returns (ModeCode) {
        return ModeCode.wrap(bytes32(uint256(1) << 248));
    }

    function _tryMode() internal pure returns (ModeCode) {
        return ModeCode.wrap(bytes32(uint256(1) << 240));
    }
}
