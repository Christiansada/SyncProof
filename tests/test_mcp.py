import importlib.util
import json
import unittest


@unittest.skipUnless(importlib.util.find_spec("mcp"), "install the mcp extra")
class Stdio(unittest.IsolatedAsyncioTestCase):
    async def test_installed_tools(self):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client

        params = StdioServerParameters(command="syncproof-mcp")
        async with stdio_client(params) as streams, ClientSession(*streams) as session:
            await session.initialize()
            tools = {t.name: t for t in (await session.list_tools()).tools}
            self.assertEqual(set(tools), {"compare_snapshots", "replay_failure"})
            self.assertEqual(
                tools["compare_snapshots"].inputSchema["properties"]["expected"][
                    "maxItems"
                ],
                500,
            )

            async def call(name, **args):
                result = await session.call_tool(name, args)
                self.assertFalse(result.isError, result.content)
                return json.loads(result.content[0].text)

            a, b = {"id": "A"}, {"id": "B"}
            r = await call(
                "compare_snapshots", expected=[a, b], actual=[b, b], keys=["id"]
            )
            self.assertEqual((r["missing"], r["duplicates"]), (["A"], {"B": 1}))
            for rows in ([a, a], [a] * 501, [{"id": ""}]):
                bad = await session.call_tool(
                    "compare_snapshots",
                    {"expected": rows, "actual": [], "keys": ["id"]},
                )
                self.assertTrue(bad.isError)
            for policy in ("naive", "guarded"):
                result = await call("replay_failure", case="delete", policy=policy)
                self.assertEqual(
                    result["unexpected"], ["B"] if policy == "naive" else []
                )
