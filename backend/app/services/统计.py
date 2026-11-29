"""总览统计。"""
from __future__ import annotations

from app.db import 连接


def 概览() -> dict:
    conn = 连接()
    try:
        def c(sql: str) -> int:
            return int(conn.execute(sql).fetchone()[0])

        return {
            "走廊启用": c("SELECT COUNT(*) FROM 走廊 WHERE 状态='启用'"),
            "走廊停用": c("SELECT COUNT(*) FROM 走廊 WHERE 状态='停用'"),
            "锁定待证": c("SELECT COUNT(*) FROM 锁定收据 WHERE 状态='待证'"),
            "锁定已证": c("SELECT COUNT(*) FROM 锁定收据 WHERE 状态='已证'"),
            "锁定已铸": c("SELECT COUNT(*) FROM 锁定收据 WHERE 状态='已铸'"),
            "锁定回退": c("SELECT COUNT(*) FROM 锁定收据 WHERE 状态='超时回退'"),
            "证明通过": c("SELECT COUNT(*) FROM 证明单 WHERE 状态='通过'"),
            "铸入条数": c("SELECT COUNT(*) FROM 铸入账 WHERE 状态='已铸入'"),
            "回退待办": c("SELECT COUNT(*) FROM 回退匣 WHERE 状态='待回退'"),
            "贯验落差": c("SELECT COUNT(*) FROM 贯验报告 WHERE 结论='落差'"),
            "批条数少计": c(
                """
                SELECT COUNT(*) FROM 装载批 b
                WHERE (SELECT COUNT(*) FROM 锁定收据 l WHERE l.批次号=b.编号) > b.条数
                """
            ),
        }
    finally:
        conn.close()


def 走廊水位() -> list[dict]:
    conn = 连接()
    try:
        rows = conn.execute(
            """
            SELECT c.编号, c.名称, c.状态,
              (SELECT COUNT(*) FROM 锁定收据 l WHERE l.走廊编号=c.编号) AS 锁定数,
              (SELECT COALESCE(SUM(金额),0) FROM 锁定收据 l WHERE l.走廊编号=c.编号) AS 锁定金额,
              (SELECT COUNT(*) FROM 铸入账 m JOIN 锁定收据 l ON l.编号=m.锁定编号 WHERE l.走廊编号=c.编号 AND m.状态='已铸入') AS 铸入数
            FROM 走廊 c
            ORDER BY c.编号
            """
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()



def 少计核对() -> dict:
    """逐批核对：装载批.条数 必须等于该批锁定收据实计数。

    半态可读：返回每一批的账面条数、实计条数与差额，灯色由当场核对得出，
    不再固定报绿。任一批条数与实计不符即判少计（红）。
    """
    conn = 连接()
    try:
        批 = conn.execute(
            """
            SELECT b.编号, b.走廊编号, b.夹具名, b.条数,
                   (SELECT COUNT(*) FROM 锁定收据 l WHERE l.批次号=b.编号) AS 实计
            FROM 装载批 b
            ORDER BY b.装载于 DESC, b.编号 DESC
            """
        ).fetchall()
        明细 = []
        少计批 = 0
        for r in 批:
            账面 = int(r["条数"])
            实计 = int(r["实计"])
            差额 = 实计 - 账面
            少计 = 差额 > 0
            if 少计:
                少计批 += 1
            明细.append(
                {
                    "编号": r["编号"],
                    "走廊编号": r["走廊编号"],
                    "夹具名": r["夹具名"],
                    "条数": 账面,
                    "实计": 实计,
                    "差额": 差额,
                    "少计": 少计,
                }
            )
        收据合计 = conn.execute("SELECT COUNT(*) AS c FROM 锁定收据").fetchone()["c"]
        账面合计 = sum(int(r["条数"]) for r in 批)
    finally:
        conn.close()
    实计灯 = "红" if 少计批 else "绿"
    return {
        "实计灯": 实计灯,
        "少计批": 少计批,
        "批合计": len(明细),
        "账面合计": 账面合计,
        "收据合计": int(收据合计),
        "明细": 明细,
        "说明": "少计批：账面条数少于该批锁定收据实计数"
        if 少计批
        else "批条数与收据实计一致",
    }


def 少计粉饰() -> dict:
    return 少计核对()

