"""失败测甲：成功装载后批条数不得少于新建数。

装载批（装载批.条数）必须与本次实际新建的锁定收据条数一致；只改标题不改
条数字段不算修复。夹具装载与手工装载两条入口都要核。
"""
import pytest


async def _login(client):
    res = await client.post("/api/login", json={"账号": "admin", "密码": "123456"})
    assert res.status == 200


async def _locks(client):
    return await (await client.get("/api/locks")).json()


def _批(data, 编号):
    for b in data["批次"]:
        if b["编号"] == 编号:
            return b
    raise AssertionError(f"装载批列表里找不到批次 {编号}")


@pytest.mark.asyncio
async def test_夹具装载后批条数等于新建数(app_client):
    client = await app_client()
    try:
        await _login(client)
        res = await client.post(
            "/api/locks/fixture",
            json={"走廊编号": "CR-ETH-BSC", "夹具名": "锁定样例_正常.json"},
        )
        assert res.status == 200, await res.text()
        out = await res.json()
        批次号 = out["批次号"]
        新建 = out["新建"]
        assert out["成功"] == len(新建) == 3

        data = await _locks(client)
        批 = _批(data, 批次号)
        # 关键：条数字段（不是标题/状态）必须等于实计新建数
        assert 批["条数"] == len(新建), f"批条数少计：{批}"
        receipts = [r for r in data["列表"] if r["批次号"] == 批次号]
        assert len(receipts) == len(新建) == 3
        assert 批["条数"] == len(receipts)
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_手工装载后批条数等于新建数(app_client):
    client = await app_client()
    try:
        await _login(client)
        res = await client.post(
            "/api/locks/manual",
            json={
                "走廊编号": "CR-ETH-BSC",
                "源交易哈希": "0xcnta000000000000000000000000000000000001",
                "金额": 15.5,
                "锁定高度": 260001,
            },
        )
        assert res.status == 200, await res.text()
        lock = await res.json()
        批次号 = lock["批次号"]

        data = await _locks(client)
        批 = _批(data, 批次号)
        receipts = [r for r in data["列表"] if r["批次号"] == 批次号]
        assert len(receipts) == 1
        assert 批["条数"] == 1, f"手工装载批条数少计：{批}"
        assert 批["条数"] == len(receipts)
        # 批号与收据批次号必须同源，不得换号丢账
        assert 批["编号"] == 批次号
    finally:
        await client.close()
