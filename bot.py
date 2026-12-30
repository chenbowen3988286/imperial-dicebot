## Dicebot made originally for Imperial Dawn, one of the better TTRPGs

from collections import defaultdict
import random
import re

import discord

from player_stats import PlayerStats

dawn_regex = re.compile("^r(\d{1,3})(.*)", re.IGNORECASE)       ## Rolling Imperial Dawn Dice r3, r8, r9k, etc
generic_regex = re.compile("^(\\d{0,4})d(\\d+)\s*([+-]\s*\\d+)?(.*)", re.IGNORECASE)
dice_manager_dict = defaultdict(PlayerStats)

MAGIC_EFFECTS = (
    "Your shadow acts out your next move a heartbeat early.",
    "A tiny rain cloud follows the tallest person in the room.",
    "The next door you open smells of the sea.",
    "Every coin in your pocket turns into a beetle until sunset.",
    "Your footprints sprout daisies for the next minute.",
    "A nearby animal offers you one piece of terrible advice.",
    "The next lie you tell comes out in rhyme.",
    "A key made of ice appears in your hand.",
    "Your reflection waves goodbye and walks away.",
    "For an hour, you can hear what the statues are thinking.",
    "The nearest candle burns with a cold blue flame.",
    "Your next sneeze releases a flock of paper birds.",
)


def draw_magic(amount):
    limit = len(MAGIC_EFFECTS)
    amount = amount.lstrip("0")
    usage = f"Usage: !magic [count] (1 to {limit})"
    if not amount.isdecimal() or len(amount) > len(str(limit)):
        return usage
    count = int(amount)
    if not 1 <= count <= limit:
        return usage

    effects = random.sample(MAGIC_EFFECTS, count)
    return "\n".join(f"{i}. {effect}" for i, effect in enumerate(effects, 1))


class ImperialClient(discord.Client):
    async def on_ready(self):
        print("Logged and Loaded as", self.user)

    def roll_die(self, sides : int, mention : str) -> int:
        result = random.randrange(1, sides+1)
        # print(f"{mention} rolled a {result} out of {sides}")

        for roller in [mention, "Everyone"]:
            dice_manager_dict[roller].score += result
            dice_manager_dict[roller].dice += 1
            dice_manager_dict[roller].score_per_side[sides] += result
            dice_manager_dict[roller].dice_per_side[sides] += 1

        return result


    async def on_message(self, message):
        print("{}:{}{}:{}".format(
            message.author,
            message.guild.name+":" if message.guild else "",
            message.channel,
            message.content,
        ))
        if message.author == self.user:
            return

        parts = message.content.split(maxsplit=1)
        if parts and parts[0].lower() == "!magic":
            amount = parts[1].strip() if len(parts) > 1 else "1"
            await message.channel.send(draw_magic(amount))
            return

        ## Regexs first as they are fast and it's casual coding time
        dawn_match = dawn_regex.match(message.content)
        generic_match = generic_regex.match(message.content)

        ## ID rolling
        print(generic_match)
        # print(message.author.mention)
        # print(self.admin)
        # IMPERIAL DAWN DICE ROLLS ===========================================
        if dawn_match:
            results = ""
            score = 0
            dice_count = int(dawn_match.group(1))
            for i in range(dice_count):
                die = self.roll_die(6, message.author.mention)
                if die >= 3:
                    score += 1
                    results += f" **[{die}]**"
                else:
                    results += f" [{die}]"


            ## Final Formatting
            if len(results) > 400:
                results = "[lots of dice]"
            memo = dawn_match.group(2)
            memo = f" re: {memo}" if memo else ""

            await message.channel.send(f"**{message.author.mention}** got {score} successes {results}{memo}")
        # GENERIC DICE ROLLS =================================================
        elif generic_match:
            results = ""
            dice = int(generic_match.group(1).replace(" ", "")) if generic_match.group(1) else 1
            sides = int(generic_match.group(2))
            bonus = int(generic_match.group(3).replace(" ", "")) if generic_match.group(3) else 0
            score = bonus ## Final +/- is a good place to start scoring
            for i in range(dice):
                roll_score = self.roll_die(sides, message.author.mention)
                score += roll_score
                results = f"{results}[{roll_score}]"


            ## Final Formatting
            if len(results) > 400:
                results = "[lots of dice]"
            memo = generic_match.group(4)
            memo = f"re: {memo}" if memo else ""

            await message.channel.send(f"{message.author.mention} rolled {results}\nTotal: {score} {memo}")
        elif message.content.startswith("!reset") and message.author.mention == self.admin:
            dice_manager_dict.clear()
            await message.channel.send(f"I kill at your command, {self.admin}!\no7")
        elif message.content.startswith("!report"):
            admin_call = message.author.mention == self.admin       ## Only admin can get reports on everyone bc it does ping people
            for mention, record in dice_manager_dict.items():
                if admin_call or mention == message.author.mention:
                    await message.channel.send(record.get_report(mention))



    def activate(self):
        with open(".token", "r") as file:
            token = file.read().strip()
        with open(".admin", "r") as file:
            self.admin = file.read().strip()
        self.run(token)

if __name__ == "__main__":
    intents = discord.Intents.default()
    intents.message_content = True
    client = ImperialClient(intents=intents)
    client.activate()
