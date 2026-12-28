from src.schema import DramaIR


def check_continuity(ir: DramaIR) -> list[str]:
    """
    檢查跨鏡頭的狀態連續性。
    規則：前一個鏡頭的 state_after，必須出現在下一個鏡頭的 state_before 中，且值相同。
    """
    violations: list[str] = []

    for i in range(len(ir.shots) - 1):
        curr = ir.shots[i]
        nxt = ir.shots[i + 1]

        for key, val in curr.state_after.items():
            expected = nxt.state_before.get(key)

            if expected is None:
                violations.append(
                    f"Shot {nxt.shot_id}: 缺少 '{key}' 的起始狀態"
                    f"（應繼承 Shot {curr.shot_id} 結束時的 '{val}'）"
                )
            elif expected != val:
                violations.append(
                    f"Shot {nxt.shot_id}: '{key}' 狀態不連續"
                    f"（Shot {curr.shot_id} 結束={val}，本鏡頭開始={expected}）"
                )

    return violations