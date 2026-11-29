"""争用失败测：双装载互盖少计条数。

两个装载（两条会话/并发）不得互相覆盖或丢失批条数；每次装载各自成批，
批次号唯一且条数与各自收据实计一致，互不覆盖。
"""
import asyncio

import pytest


async def _login(client):
    res = await client.post("/api/login", json={"账号": "admin", "密码": "123456"})
    assert res.status == 200


def _批(data, 编号):
    for b in data["批次"]:
        if b["编号"] == 编号:
            return b
    raise AssertionError(f"装载批列表里找不到批次 {编号}")


@pytest.mark.asyncio
async def test_双装载互不覆盖条数(app_client):
    client = await app_client()
    try:
        await _login(client)

        async def 一装(走廊, 哈希, 高度):
            return await client.post(
                "/api/locks/manual",
                json={
                    "走廊编号": 走廊,
                    "源交易哈希": 哈希,
                    "金额": 3.0,
                    "锁定高度": 高度,
                },
            )

        r1, r2 = await asyncio.gather(
            一装("CR-ETH-BSC", "0xcntc1aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", 271001),
            一装("CR-BASE-OP", "0xcntc2bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb", 271002),
        )
        assert r1.status == 200, await r1.text()
        assert r2.status == 200, await r2.text()
        d1, d2 = await r1.json(), await r2.json()
        assert d1["批次号"] != d2["批次号"], "双装载批次号互相覆盖"

        data = await (await client.get("/api/locks")).json()
        b1 = _批(data, d1["批次号"])
        b2 = _批(data, d2["批次号"])
        # 两批都必须在、条数各自实计为 1，互盖不成立
        assert b1["条数"] == 1, f"批一少计/被盖：{b1}"
        assert b2["条数"] == 1, f"批二少计/被盖：{b2}"
        r1cnt = len([r for r in data["列表"] if r["批次号"] == d1["批次号"]])
        r2cnt = len([r for r in data["列表"] if r["批次号"] == d2["批次号"]])
        assert r1cnt == b1["条数"] == 1
        assert r2cnt == b2["条数"] == 1
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_手工与夹具并发同走廊互不覆盖(app_client):
    client = await app_client()
    try:
        await _login(client)

        async def 夹具装():
            return await client.post(
                "/api/locks/fixture",
                json={"走廊编号": "CR-ETH-BSC", "夹具名": "锁定样例_正常.json"},
            )

        async def 手工装():
            return await client.post(
                "/api/locks/manual",
                json={
                    "走廊编号": "CR-ETH-BSC",
                    "源交易哈希": "0xcntc000000000000000000000000000000000001",
                    "金额": 4.0,
                    "锁定高度": 270001,
                },
            )

        rf, rm = await asyncio.gather(夹具装(), 手工装())
        assert rf.status == 200, await rf.text()
        assert rm.status == 200, await rm.text()
        df, dm = await rf.json(), await rm.json()
        assert df["批次号"] != dm["批次号"]

        data = await (await client.get("/api/locks")).json()
        bf = _批(data, df["批次号"])
        bm = _批(data, dm["批次号"])
        assert bf["条数"] == len(df["新建"]) == 3
        assert bm["条数"] == 1
        # 两条批都在，且各自条数=各自收据数
        assert bf["条数"] == len([r for r in data["列表"] if r["批次号"] == df["批次号"]])
        assert bm["条数"] == len([r for r in data["列表"] if r["批次号"] == dm["批次号"]])
    finally:
        await client.close()
