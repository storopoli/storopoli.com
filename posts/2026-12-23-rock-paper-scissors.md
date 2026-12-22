---
title: Rock, Paper, Scissors With One Coin
date: 2026-12-23
author: Jose Storopoli
description: "Four people watch the same coin tosses. Their scores have exactly the same distribution, and yet Alice beats Bob, Bob beats Carol, Carol beats Dave and Dave beats Alice."
tags: [probability]
published: true
---

I'm going to toss a fair coin a few times. Four people are watching, and
each of them will write down one number.

Alice counts the tosses after which heads is ahead, meaning we've seen more
heads than tails so far. Bob waits until the end, finds the moment when heads
had its biggest lead, and writes down which toss that was.[^first] Carol does
what Alice does, but for tails. Dave does what Bob does, also for tails.

[^first]: If heads reaches its biggest lead more than once, Bob takes the
    first time. If heads is never ahead, he writes down zero.

Say I get heads, heads, tails. Heads was ahead after all three tosses, so
Alice writes down 3. Its lead peaked after the second toss, so Bob writes
down 2. Tails was never ahead. Carol and Dave write down 0.

Now pick two of them and compare their numbers. The larger one wins.
**Who would you rather be?**

It sounds like it shouldn't matter. However many times I toss the coin, all
four numbers have *exactly the same distribution*. Whatever the probability
that Alice writes down 3, it's the same for Bob, for Carol and for Dave.
That Alice and Bob agree is a theorem Erik Sparre Andersen proved in 1953.
Carol and Dave come for free, since the coin doesn't care which side we
call heads.

And yet Alice beats Bob, Bob beats Carol, Carol beats Dave and Dave beats
Alice. By "beats" I mean you're more likely to win than to lose.
**It's rock, paper, scissors with four players**, and it works for any number
of tosses from three on.

That's the main result of a new paper of mine, *The arcsine laws play
rock–paper–scissors*, available on [arXiv](https://arxiv.org/abs/2612.36888).

Here's the intuition.

## Three tosses

There are eight ways to toss a coin three times, all equally likely. This is
what everybody writes down.

| Tosses | Alice | Bob | Carol | Dave |
|:------:|:-----:|:---:|:-----:|:----:|
| HHH    | 3     | 3   | 0     | 0    |
| HHT    | 3     | 2   | 0     | 0    |
| HTH    | 2     | 1   | 0     | 0    |
| HTT    | 1     | 1   | 1     | 3    |
| THH    | 1     | 3   | 1     | 1    |
| THT    | 0     | 0   | 2     | 1    |
| TTH    | 0     | 0   | 3     | 2    |
| TTT    | 0     | 0   | 3     | 3    |

Go down the columns first. Each one has three 0s, two 1s, one 2 and two 3s.
There's your identical distribution.[^arcsine]

[^arcsine]: 0 and 3 come up more often than 1 and 2. If I toss the coin many
    times and you divide each number by the number of tosses, you get
    something close to the
    [arcsine distribution](https://en.wikipedia.org/wiki/Arcsine_distribution),
    which piles up near 0 and 1. That's the arcsine in the title of the
    paper.

Now go across the rows and compare Alice with Bob. She wins on HHT and HTH.
He wins on THH. The other five are ties, so it's two to one for Alice.

Bob against Carol? He wins on the first three rows and on THH. She wins on
the last three. HTT is a tie, so it's four to three for Bob.

You don't need the table for the other two games. Swap heads and tails.
Alice becomes Carol and Bob becomes Dave. So if Alice beats Bob two to one,
Carol beats Dave two to one. And if Bob beats Carol four to three, Dave
beats Alice four to three.

We're back at Alice.[^diagonal]

[^diagonal]: I skipped Alice against Carol and Bob against Dave. The same swap
    turns each of those games into itself with the players trading places,
    so they're fair for any number of tosses. With only one or two tosses,
    all six games are fair.

## Doesn't the same distribution make it fair?

It would if they each had their own coin. Alice tosses hers, Bob tosses his,
and they compare two numbers that have the same distribution and nothing to do
with each other. You could swap the players and nobody would notice.

But they're all watching the same coin. The distribution tells you how often
Alice writes down 3, but not what Bob has on his piece of paper when she does.

It isn't hard to rig a game like this. Put three slips of paper in a hat.
The first one gives me 1 point, you 2 and your sister 3. The second gives us
2, 3 and 1, and the third gives us 3, 1 and 2. Now draw one. Each of us is
equally likely to get 1, 2 or 3 points. But you beat me two times out of
three, your sister beats you two times out of three, and I beat her two times
out of three.

I picked those numbers to make it happen. The same goes for
[nontransitive dice](https://en.wikipedia.org/wiki/Intransitive_dice),
where each die beats the next one and the last one beats the first.
Somebody had to sit down and choose what to write on the faces.[^dice]

[^dice]: And they can't all have the same faces. You roll each die separately,
    so with equal distributions we'd be back to everybody having their
    own coin.

Nobody sat down and chose Alice, Bob, Carol and Dave. How long heads was ahead
and when its lead peaked are old questions about coin tossing. The classical
theorem takes the numbers one at a time and tells you they all have the same
distribution. It doesn't tell you who wins when you put two of them side by
side, and as far as I know nobody had asked.[^litt]

I think it's worth asking. You can't tell these four apart by looking at
their histograms. If any game were going to be fair without somebody making
it fair, you'd think it would be this one.

[^litt]: There's a similar puzzle by Daniel Litt that a lot of people discussed
    in 2024. Alice gets a point for every HH and Bob gets one for
    every HT. They score the same on average, but
    [Bob is more likely to win](https://arxiv.org/abs/2405.16660). In that
    game only the averages agree. The distributions are different.

## Who gets paid after the peak?

Let's follow one game of 15 tosses. I'll pay Bob one point per toss until
heads reaches its biggest lead, and nothing from then on. He ends up with
the number he would've written down. Alice gets a point whenever a toss
leaves heads ahead, and Carol whenever it leaves tails ahead.

![A blue square is a point. The dashed line marks the peak, where Bob gets his last one.](/images/rock-paper-scissors/peak.svg)

Until the peak, the best Alice can do is keep up with Bob. She drops a point
whenever heads isn't ahead. Here that happens once, on the second toss,
which leaves heads and tails tied.

After the peak Bob is done and Alice isn't. Heads is still ahead after tosses
8, 9, 10 and 11, so she picks up four more points. She wins by
$4 - 1 = 3$.

This works for any sequence of tosses. Alice's margin over Bob is the number
of tosses *after* the peak with heads ahead, minus the number of tosses
*up to* the peak with heads not ahead.

Why would the first number beat the second more often than it loses to it?
Look at the peak. Heads has a lead of three there, and a lead can only change
by one at a time. To get back to a tie it has to go through two and one, and
Alice gets paid for both as long as I don't run out of tosses. On the way up
she only drops a point if heads is tied or behind, and it doesn't have to be.

Now do Bob against Carol. Bob gets paid for the whole climb. If tails is
ahead for part of it, Carol gets paid too and they're even on those tosses.
After the peak Bob gets nothing, but Carol has to wait for heads to lose its
entire lead before she can score. In the picture she gets her first point on
toss 13, when Bob already has seven.

So Bob gets paid on the way up and Alice gets paid on the way down, while
Carol waits. At the peak of heads that gives us Alice over Bob over Carol.
The same argument at the peak of tails gives us Carol over Dave over Alice,
and we've gone around in a circle.

I haven't proved anything yet. This is a heuristic, and you can poke holes in
it. For one, the peak isn't always above zero. If heads never takes the lead,
Alice and Bob tie at zero and Carol beats Bob. That's what happens in the last
three rows of the table, and they're the only ones where Bob loses to Carol.

## Alice can't be ahead on average

Here's a bigger hole. If the way down keeps paying Alice, shouldn't her number
be larger than Bob's on average? It can't be. They have the same distribution,
so they have the same average.

If Alice wins more often, then, **she has to win by less**. In the table she
wins twice by one point and loses once by two. Bob beats Carol by 3, 2, 1 and
2 points and loses to her by 2, 3 and 3, which is eight points each way.

What does it look like when Bob beats Alice?

![Heads spends the first eight tosses tied or behind and peaks late. Bob wins 13 to 6.](/images/rock-paper-scissors/late-peak.svg)

Heads falls behind right away, takes forever to come back and only then
reaches its peak. Bob gets paid for all 13 tosses it took to get there.
Alice doesn't see a point until toss 9.

With 100 tosses, Alice wins about 49.0% of the time and Bob about 39.2%. The
rest are ties. How much bigger does Bob's average win have to be for the two of
them to come out even?

$$
0.4904 / 0.3915 approx 1.25
$$

About 25% bigger than Alice's.

## What about a million tosses?

Three tosses fit in a table. For *every* number of tosses I need a proof, and
it has two halves that both need a computer.

Up to 2,500 tosses, the computer works out the probabilities. It doesn't go
through all the sequences, since $2^2500$ is a number with 753 digits. Once you
know when the peak happened and how high it was, what came before it is
independent of what came after, so you can count the two sides separately and
put them together. In all four games the probability of winning is larger than
the probability of losing by at least $1/16$. With four tosses it's exactly
$1/16$. Alice beats Bob on four of the 16 sequences and loses on three.

Past 2,500 tosses I compare the game with its limit,
[Brownian motion](https://en.wikipedia.org/wiki/Brownian_motion), where there
are no more ties. Alice beats Bob about **55.8%** of the time and Bob beats
Carol about **54.7%** of the time. The paper bounds how far a finite game can
be from those two numbers. From 2,500 tosses on, it's never far enough to push
the margin below $1/16$.

## Can you match them up?

So Alice beats Bob for any number of tosses from three on. But the proof gets
there by comparing numbers. You can read the whole thing and still not know
*why* she always comes out ahead.

Take the three tosses one last time. Alice loses to Bob on THH. Read it
backwards and you get HHT, where she wins. She also wins on HTH, so she's got
one win to spare.

Suppose you had a rule that did this for any number of tosses. Give it a
sequence where Alice loses and it gives you back one where she wins. It never
gives you the same one twice and it never uses up all of her wins. That would
prove that Alice beats Bob, no computer needed. Find another rule for Bob and
Carol and you've got the whole cycle.

Reading backwards breaks with four tosses, because THHT is the same in both
directions. Some proofs of Sparre Andersen's theorem rearrange the tosses to
turn Alice's number into Bob's, and the classical rearrangement gets through
four tosses just fine. With five it turns THHHT into THHTH, and Alice loses on
both.

Alice wins on more sequences than she loses, so there's always *some* way to
match them up. I just don't know a rule for it, and as far as I know nobody
else does.

Try it with four tosses. Alice loses on HTHH, THHH and THHT. She wins on HHHT,
HHTH, HHTT and HTHT.

How would you pair them?
