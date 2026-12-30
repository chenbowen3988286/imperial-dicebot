import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import discord

import bot


class MagicTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.client = bot.ImperialClient(intents=discord.Intents.none())
        self.message = SimpleNamespace(
            guild=None,
            channel=SimpleNamespace(send=AsyncMock()),
            author=SimpleNamespace(mention="@wizard"),
        )
        self.addCleanup(bot.dice_manager_dict.clear)

    async def send(self, text):
        send = self.message.channel.send
        send.reset_mock()
        self.message.content = text
        await self.client.on_message(self.message)
        send.assert_awaited_once()
        return send.await_args.args[0]

    async def test_default_draw(self):
        reply = await self.send("!magic")
        self.assertIn(reply, [f"1. {item}" for item in bot.MAGIC_EFFECTS])

    @patch("bot.random.sample", return_value=["Fog", "Rain", "Snow"])
    async def test_multiple_effects(self, sample):
        reply = await self.send("!MAGIC   3 ")
        sample.assert_called_once_with(bot.MAGIC_EFFECTS, 3)
        self.assertEqual(reply, "1. Fog\n2. Rain\n3. Snow")
        self.assertFalse(bot.dice_manager_dict)

    async def test_draw_entire_list_once(self):
        reply = await self.send(f"!magic {len(bot.MAGIC_EFFECTS)}")
        effects = [line.split(". ", 1)[1] for line in reply.splitlines()]
        self.assertCountEqual(effects, bot.MAGIC_EFFECTS)
        self.assertEqual(len(set(effects)), len(effects))
        self.assertLessEqual(len(reply), 2000)

    async def test_invalid_counts(self):
        over_limit = str(len(bot.MAGIC_EFFECTS) + 1)
        for arg in ("0", "-1", "1.5", "many", "2 3", over_limit, "9" * 5000):
            with self.subTest(arg=arg):
                self.assertIn("Usage: !magic", await self.send(f"!magic {arg}"))

    async def test_unrelated_message_is_ignored(self):
        for text in ("!magician", "", "cast !magic"):
            self.message.content = text
            await self.client.on_message(self.message)
        self.message.channel.send.assert_not_awaited()

    @patch("bot.random.randrange", return_value=4)
    async def test_draw_does_not_change_dice_totals(self, roll):
        self.assertIn("2 successes", await self.send("r2"))
        await self.send("!magic 2")
        self.assertIn("Total: 9", await self.send("2d6+1"))
        self.assertEqual(roll.call_count, 4)
        for player in ("@wizard", "Everyone"):
            stats = bot.dice_manager_dict[player]
            self.assertEqual((stats.dice, stats.score), (4, 16))
