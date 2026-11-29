"""失败测乙：统计不得把少计影误标成实计绿。

实计灯必须由「装载批条数 vs 锁定收据实计」当场核对得出；存在少计仍报绿即
失败。无少计时才允许绿。
"""
import pytest

from app.db import 连接
from app.services import 统计


def _注入少计批():
    """直接落一条少计影：批条数 0，但挂 1 条锁定收据。"""
    conn = 连接()
    try:
        conn.execute(
            "INSERT INTO 锁定收据(编号, 走廊编号, 批次号, 源交易哈希, 金额, 资产符号, 锁定高度, 状态, 装载于, 备注)"
            " VALUES (?,?,?,?,?,?,?,?,?,?)",
            (
                "LK-CNTBAD1",
                "CR-ETH-BSC",
                "BAT-CNTBAD",
                "0xcntb000000000000000000000000000000000001",
                1.0,
                "USDC",
                260101,
                "待证",
                "2026-01-01 00:00:00",
                "少计影",
            ),
        )
        conn.execute(
            "INSERT INTO 装载批(编号, 走廊编号, 夹具名, 条数, 状态, 装载于) VALUES (?,?,?,?,?,?)",
            ("BAT-CNTBAD", "CR-ETH-BSC", "注入", 0, "完成", "2026-01-01 00:00:00"),
        )
        conn.commit()
    finally:
        conn.close()


@pytest.mark.asyncio
async def test_统计实计灯随少计变红(app_client):
    client = await app_client()  # 建库 + 种子
    try:
        # 干净态：无少计应报绿（条数与收据一致）
        clean = 统计.少计粉饰()
        assert clean["实计灯"] == "绿", f"干净态误报：{clean}"

        _注入少计批()
        脏 = 统计.少计粉饰()
        assert 脏["实计灯"] != "绿", f"少计影被误标实计绿：{脏}"
        assert 脏["实计灯"] == "红"
        assert 脏.get("少计批", 0) >= 1
        assert 脏["收据合计"] >= 1
    finally:
        await client.close()
