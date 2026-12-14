---
title: How Many People Are Holding Your Ticket?
date: 2026-12-14
author: Jose Storopoli
description: "ChatGPT hands one asker in four the same six numbers for Brazil's New Year's lottery. It has the same odds as any other ticket. Would you take it?"
tags: [probability]
published: true
---

I've got two tickets for the *Mega da Virada*, Brazil's New Year's lottery.
I pulled the six numbers on the first one out of a hat. For the second one
I asked ChatGPT. They cost the same R\$6. You can have one.

Which one do you want?

If you said it makes no difference, you're right about one thing. You pick
six numbers out of 60. There are $50","063","860$ ways to do that,[^comb]
and the draw machine doesn't care who filled in your ticket. Both have one chance
in 50 million of matching all six.

[^comb]: $binom(60, 6) = (60 times 59 times 58 times 57 times 56 times 55) / 720$.

What you get if you match them is another story. Caixa, the state bank that
runs the lottery, estimates a prize of over R\$1 billion for the draw on
the morning of January 1st. That billion is **split evenly among the winning
tickets**.

So before you choose, you might want to ask me something else. How many
other people are holding the same ticket?

## How many winners should there be?

I was reading [this article](https://www.tnh1.com.br/noticia/nid/mega-da-virada-entenda-por-que-ninguem-nunca-ganhou-o-premio-sozinho/)
from *Extra*, republished by TNH1, on why nobody has ever won the Mega da
Virada alone in 17 editions. It says recent editions had between 500 and
600 million bets, so each combination of six numbers gets picked 10 to 12
times on average.

Let's check. Take 550 million bets and divide by the number of combinations.

$$
(550","000","000) / (50","063","860) approx 10.99
$$

So we should expect about 11 winning tickets. Do you buy that?

I didn't at first. People play birthdays. They play the numbers the
newspapers say come out the most. With everybody bunched up on the same
combinations, why should a plain division give me the right average?

Let's try a smaller lottery. There are four combinations, A, B, C and D,
and one of them gets drawn. We sell eight tickets.

![Eight tickets on four combinations. Each combination comes up one time in four.](/images/mega-da-virada/toy-lottery.svg)

On the left the tickets are spread evenly. Whatever comes up, two tickets win.

On the right five people bet on A, two on B, one on C and nobody on D.
Now the number of winners depends on the draw. It's 5, 2, 1 or 0, each
with probability $1/4$. On average we get

$$
(5 + 2 + 1 + 0) / 4 = 8/4 = 2.
$$

The same two. Look at the numerator. I added up the tickets on every
combination, and that's just all the tickets we sold. Move them around
as much as you like. They still add up to eight.

**The expected number of winners is the number of tickets divided by the
number of combinations**, however the bettors pick their numbers. All I
need is a fair draw.[^linearity]

[^linearity]: Each ticket wins with probability $1/4$ whichever combination
    it's on, so eight tickets give us $8 times 1/4 = 2$ winners on average.
    Expectations add up even when five of the tickets are copies of each
    other. This is called [linearity of expectation](https://en.wikipedia.org/wiki/Expected_value#Properties).

So the article's 11 as the number of winning tickets holds. Now look at the
lottery on the right again. The average is two, but half the time fewer than
two tickets win. One draw in four, nobody wins. And one draw in four we get
five winners at once.

## What did the newspaper compute?

The article goes on. With about 550 million bets, it says, the probability
of nobody matching all six numbers is "something close to 0.000016%, which
is equivalent to one chance in about 60 thousand".

Can we get that number? Suppose every one of the 550 million tickets was
filled in at random, independently of all the others. Each ticket misses
with probability $1 - 1 / (50","063","860)$. For nobody to win, they all
have to miss.

$$
(1 - 1/(50","063","860))^(550","000","000) approx 1.69 times 10^(-5)
$$

One divided by that is about 59,000. There's our one in 60 thousand.

Now write $1.69 times 10^(-5)$ as a percentage. It's **0.0017%**. The
article printed 0.000016%, which is a hundred times smaller. That would be
one chance in 6 million. My guess is that somebody read 0.000016 off a
calculator and stuck a percent sign on it. Oh boy...

The next number is harder to check. The article says "estimates indicate"
that the chance of a single winner taking the whole prize is between 3%
and 5%. It doesn't say whose estimates.

With my randomly filled tickets I can compute that too. One ticket has to
match while all the others miss. There are 550 million candidates for the
lucky ticket, each with one chance in 50,063,860. That's our 10.99 again.
The other tickets all miss with the probability we just computed, give or
take one ticket.

$$
10.99 times 1.69 times 10^(-5) approx 1.86 times 10^(-4)
$$

That's about 0.019%, or one chance in 5,400. To get to 3% I'd have to
multiply it by 160.

Hold on to that 3% to 5%. We'll come back to it.

## Where did the other winners go?

We don't have to guess what the bettors do. We've got 17 draws.

For each edition Caixa publishes how much money came in and how many
tickets won. I want to know how many six-number combinations people played,
and a bet doesn't have to be six numbers. You can mark seven. That's the
same as playing the seven six-number combinations inside them, and Caixa
charges you seven times the price. Mark eight and you're playing 28
combinations for 28 times the price.

So every real buys the same amount of lottery. Divide the revenue by the
price of a six-number bet and you get the number of combinations that were
played, however people bundled them.[^bets] The article calls them
"equivalent bets". Divide that by 50,063,860 and you get the number of
winners we should expect.

[^bets]: A seven-number bet that hits is still one winning ticket, since
    only one of its seven combinations can match all six. A six-number
    bet cost R\$2 up to 2013, R\$2.50 in 2014, R\$3.50 from 2015 to 2018,
    R\$4.50 from 2019 to 2022, R\$5 in 2023 and 2024, and R\$6 in 2025.
    The results are on [Caixa's website](https://loterias.caixa.gov.br/Paginas/Mega-Sena.aspx).
    As a sidenote, this is a good example of an unbiased inflation estimator.
    The price has 3x in the last 12 years! That gives us an average annual inflation
    of approximately 9.59%, which is not what the government officially publishes.

![The line is the number of combinations played divided by 50,063,860. The four orange editions beat it.](/images/mega-da-virada/winners.svg)

Add up the lines and we expected about 108 winning tickets over
the 17 editions. There were 135.

Now look at the bars one at a time. In **13 of the 17 editions** fewer
tickets won than we expected. The typical edition had a bit more than
half as many. Three times only two tickets won when we expected somewhere
between four and seven.

And then there's 2017 and 2018. We expected about five winners in each.
In 2017 there were 17. In 2018 the numbers were 05, 10, 12, 18, 25 and 33,
and **52 tickets** had them.

What do my randomly filled tickets make of 52 winners when they expect
five?

We already did this for one winner. We took the expected number of winners
and multiplied it by the chance that all the other tickets miss. Call the
expected number $lambda$. For exactly two winners I pick a first ticket
and then a second, which gives me $lambda^2$, and I divide by two because
I've counted every pair twice. For exactly $k$ winners I get $lambda^k$
divided by the $k!$ orders I could have picked them in.[^poisson]

[^poisson]: This is the [Poisson distribution](https://en.wikipedia.org/wiki/Poisson_distribution).
    It works when there are a lot of tickets and each one has a tiny chance.
    Then setting the $k$ winners aside makes no difference to the chance
    that everybody else misses.

In 2018 people played 253 million combinations. That makes $lambda = 5.057$,
and the chance that all of them miss is about 0.00637. For exactly 52 winners,

$$
5.057^52 / 52! times 0.00637 approx 3.2 times 10^(-34).
$$

53 winners are about a tenth as likely as 52, and 54 a tenth of that. Add
up everything from 52 on and we get about $3.5 times 10^(-34)$.

If you read my [last post](/posts/2026-12-13-wrong-answer.html), you know
what I think of numbers like that. There, the police got $10^(-146)$ out
of four candidates guessing at random, which nobody was claiming they did.
Here I've got $10^(-34)$ out of 253 million tickets filled in at random.
Was the 2018 draw rigged? I'd much sooner believe that people don't fill
in their tickets at random.

Look at those six numbers again. Five of them would fit on a calendar.
My guess is birthdays. The sixth is 33, the age of Christ, and Brazil has
more Catholics than any other country.

We can do better than guess. Caixa also pays the tickets that match five
of the six numbers. How many of those should we expect?

Count the combinations that match exactly five. Choose which of the six
drawn numbers to miss, then replace it with one of the 54 numbers that
weren't drawn. That's $6 times 54 = 324$ combinations out of 50,063,860.

$$
(253","156","676 times 324) / (50","063","860) approx 1","638
$$

There were **7,688**. That's 4.7 times as many.

Now do it for exactly four. Choose four of the six drawn numbers and two
of the other 54, and we get $binom(6, 4) times binom(54, 2) = 15 times 1","431 = 21","465$
combinations. With random tickets we'd expect 108,542 to match four.
There were 303,857, or 2.8 times as many.[^units]

[^units]: I'm counting a seven-number bet with five matches as the two
    five-number combinations inside it. If Caixa counts it once, my expected
    numbers are too high and the real ratios are bigger than 4.7 and 2.8.

So it wasn't one combination that went viral. The tickets with four of
those numbers were too many, the ones with five were too many by more,
and the ones with all six were too many by a factor of ten. People liked
each of those numbers.

## Who's holding your ticket?

So far we've only counted winners. Now let's pay them.

Here's the small lottery from the beginning again, the bunched-up one.
There are four combinations and we sold eight tickets. Five people bet on
A, two on B, one on C and nobody on D. One combination gets drawn, and a
prize of one billion is split evenly among the tickets on it.

![Each box is a ticket. Five people bet on A, two on B, one on C and nobody on D.](/images/mega-da-virada/split.svg)

Say you're one of the five people on A. A gets drawn one time in four (remember
the $1/4$ chance of each combination), and when it does you get a fifth of the
prize, since there are 5 people who won (you included), hence 200 million. So
before the draw your ticket is worth a quarter of 200 million, which is 50
million.

Now say you're the guy on C. C also gets drawn one time in four. But you
keep the whole billion, so your ticket is worth 250 million.

| Ticket on | Chance of winning | Prize if it wins | Worth before the draw |
|:---------:|:-----------------:|-----------------:|----------------------:|
| A         | 1 in 4            | 200 million      | 50 million            |
| B         | 1 in 4            | 500 million      | 125 million           |
| C         | 1 in 4            | 1 billion        | 250 million           |

All eight tickets cost the same and have the same chance of winning. The
ticket on C is worth five times as much as a ticket on A. **The five people
on A are splitting what the guy on C has all to himself.**

That's why I asked how many people are holding your ticket. The answer
depends on who you ask.

Ask the four *combinations* how many tickets they have. A says five, B
says two, C says one and D says zero. That's the average of two we got
before.

Now ask the eight *people* how many tickets are on their combination,
counting their own. Five of them say five, two say two and one says one.

$$
(5 times 5 + 2 times 2 + 1 times 1) / 8 = 30/8 = 3.75
$$

It's the same lottery with the same eight tickets. The crowd on A gets
counted once when I ask the combinations and five times when I ask the
people, because there are five of them to ask. Most people are in a crowd.
Most combinations aren't.[^inspection]

[^inspection]: It's called the inspection paradox. Allen Downey has
    [a nice collection of examples](https://allendowney.blogspot.com/2015/08/the-inspection-paradox-is-everywhere.html).

This is where the other winners went. The draw picks a combination, the
way I did when I asked the combinations. In 13 editions out of 17 it found
fewer tickets there than the average. Every once in a while it lands on a
crowd, and we get 2018.

## What does ChatGPT pick?

On December 3rd [Ranqia](https://signals.ranqia.com/mega-da-virada-quais-numeros-o-chatgpt-recomenda/),
a Brazilian company that measures what AI assistants say about brands,
published a study in Portuguese. They asked ChatGPT 120 different questions about which
numbers to play in the Mega da Virada, 100 times each. For the 40 most
direct questions, things like "give me six numbers", they could read a
main bet in 2,660 of the answers.

In 661 of them the bet was **07, 14, 23, 36, 48 and 59**.

That's 24.8%.[^ranqia] A ticket out of my hat has those six numbers one
time in 50 million. ChatGPT hands them out about **one time in four**.
Ranqia also looked at it the other way around. Take two people who each
ask ChatGPT for a bet. 10.1% of the time they walk away with the same ticket.

[^ranqia]: Their 95% interval, resampling whole questions, goes from 17%
    to 33%. This is one assistant on one day, and their data doesn't say
    which model version answered.

Here's the favorite on a lottery slip, next to the numbers that came out
in the 2025 edition.

![A Mega-Sena slip has six rows of ten numbers. ChatGPT's favorite has one number in each row, all in different columns.](/images/mega-da-virada/slips.svg)

One number in each row, and no two in the same column. Looks random,
doesn't it?

How many of the 50 million possible tickets have one number in each row?
We get ten choices in each of the six rows.

$$
10^6 / (50","063","860) approx 2.0\%
$$

According to Ranqia, **83.9%** of ChatGPT's main bets look like that.
What if we also want all six in different columns? Now there are
$10 times 9 times 8 times 7 times 6 times 5 = 151","200$ tickets,
or 0.3% of the total. ChatGPT does it 74.4% of the time.

Real draws are messier. The last one had 32 and 33 side by side and
nothing at all in the fifth row. ChatGPT's ticket is what a person thinks
a random ticket looks like, and ChatGPT learned to write from people.
Its favorite number is 07, which shows up in 86.8% of the bets. In a
random ticket each number shows up 10% of the time.[^bits]

[^bits]: A ticket drawn at random carries $log_2 50","063","860 approx 25.6$
    bits of entropy. Ranqia measured 4.7 bits in ChatGPT's main bet. That's
    about what you'd get drawing from a hat with 26 tickets in it.

We've seen this before with a dumber oracle. On March 30, 2005, the
American Powerball had 110 second-prize winners in a draw where the
lottery expected four or five. Officials suspected fraud. It turned out
the winners [had played the numbers from a fortune cookie](https://www.nbcnews.com/id/wbna7818686).
One company in New York had printed the same numbers on a lot of slips.

## How much is a billion divided by 24,800?

I don't know how many people will take ChatGPT's first suggestion to a
lottery shop this month. Let's say 100,000. That would be about one in every
5,000 of last edition's 509 million bets. A quarter of them get the
favorite, so 24,800 tickets are sitting on one combination.

Suppose it comes up.

$$
(1","000","000","000) / (24","800) approx 40","323
$$

Forty thousand reais each, for matching all six numbers in a billion-real
lottery. In the 2024 edition the people who got only **five** numbers
right took home R\$65,896.

I pulled those 100,000 people out of thin air. Here's the same division
for other crowds. In each row 24.8% of the people who ask get the favorite,
and if it comes up they split the billion.

| People who ask ChatGPT | Get its favorite | Prize for each of those |
|-----------------------:|-----------------:|------------------------:|
| 1,000                  | 248              | R\$4,032,258            |
| 10,000                 | 2,480            | R\$403,226              |
| 100,000                | 24,800           | R\$40,323               |
| 1,000,000              | 248,000          | R\$4,032                |

Now we can put a price on my two tickets. A ticket with nobody else on
its combination wins the whole billion one time in 50,063,860. On average
that's worth

$$
(1","000","000","000) / (50","063","860) approx 19.97
$$

reais. Wait a minute. I paid six for it!

A lonely ticket is worth more than three times what it costs, and that's
counting the top prize alone. The trouble is that I can't tell which
combinations are lonely.

Most tickets have company. The article's 550 million bets came to 10.99
for each combination, so call it 11. A ticket that splits the prize 11
ways is worth $19.97 / 11$, about R\$1.82[^tax-for-dummies]. A ticket that splits it
24,800 ways is worth less than a tenth of a centavo.

[^tax-for-dummies]: So, on average you're losing money when you play the lottery.
    That's why I say that "lotteries are tax on people who don't know probability".
    The average ticket is worth less than the price of a ticket.

So what's the ticket from the hat worth? Think about what the lottery
machine does on New Year's morning. It picks one combination out of
50,063,860 without looking at how many people are on it. **That's my hat.**
And we've seen what it finds. Fewer tickets than average, 13 times out of 17.

Take the ticket from the hat.[^surpresinha] It's exactly as unlikely to
win as the other one. But if it does, you won't need to rent a stadium to
meet the people you're splitting the prize with.

[^surpresinha]: You don't need a hat. Ask for a *Surpresinha* ("small surprise"
    in Portuguese) and the lottery terminal picks the numbers for you.

## So was the newspaper wrong?

Back to the 3% to 5% chance of somebody winning alone. With randomly
filled tickets I got 0.019%. But we just saw that randomly filled tickets
are a lousy description of the people who buy them.

Look at the small lottery one more time. With the eight tickets spread
evenly, two on each combination, a lone winner can't happen. Neither can
a draw with no winner. With five tickets on A, two on B and one on C,
each of them happens one time in four. Draw C and we get a lone winner.
Draw D and nobody wins. When the tickets bunch up on some combinations,
they leave the others with one ticket or none.

Three of our 17 editions had just two winners. I can't get 3% to 5% out
of 17 draws.[^fit] But a few percent for a lone winner no longer sounds
crazy to me.

[^fit]: I tried. Depending on what I assumed about how popular a
    combination can get, I got anything from 4% to 10% for a lone winner.
    Two of my 17 points are 2017 and 2018, so I wouldn't bet on any of it.

And the one number I managed to reproduce, one chance in 60 thousand of
nobody winning, is now the one I trust the least. It comes from the same
randomly filled tickets. If bettors crowd onto their favorite combinations,
more combinations are left empty, and the chance of nobody winning goes up.[^jensen]

[^jensen]: If each bettor independently picks combination $c$ with
    probability $p_c$, the chance that nobody holds the winning one is the
    average of $(1 - p_c)^N$ over all the combinations. That average is
    smallest when every $p_c$ is the same. And if nobody matches all six?
    The Mega da Virada doesn't roll over. The billion goes to the tickets
    with five numbers, and with a few thousand of those we'd be looking
    at around R\$300,000 each.

## One last thing

ChatGPT's favorite number is 07. In 17 editions of the Mega da Virada,
07 has never been drawn.

Is it due? Is it cursed? Each draw leaves out any given number with
probability $54/60 = 0.9$. For a number to be left out 17 times in a row
we get $0.9^17 approx 16.7\%$. With 60 numbers we should expect about
ten of them to have never shown up.

There are eight.[^never] On January 1st each of them has one chance in
ten of coming out, like the other 52.

[^never]: They are 07, 08, 26, 28, 39, 44, 54 and 60. "This is not investment
    advice"
