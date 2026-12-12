---
title: Two Medium Pizzas or One Large?
date: 2026-12-12
author: Jose Storopoli
description: "A Domino's ad, Paul Lockhart's lament, and how much cheese you lose by leaving the crust on your plate."
tags: [math]
published: true
---

I saw this ad from Domino's here in Brazil.

![Domino's Brazil. Take two, pay for one.](/images/pizza/dominos.png)

Suppose I can get **two medium pizzas for the price of one large**.[^tuesday]
I'm hungry. Which order gets me more pizza?

[^tuesday]: The [Tuesday deal in Brazil](https://atendimentodominos.zendesk.com/hc/pt-br/articles/360058813451-TER%C3%87A-2x1)
    makes the cheaper of two eligible pizzas free. The bit about the two
    orders costing the same is mine.

If your answer is "How the hell am I supposed to know how big a medium pizza is?"
you've already improved the question considerably.

[Domino's](https://atendimentodominos.zendesk.com/hc/pt-br/articles/360058373232-Tamanho-das-pizzas)
says a medium is 30 cm across and a large is 35 cm.
Both come in eight slices.
I can get you sixteen slices out of the large if you lend me a knife.

Let's assume the pizzas are round and equally thick, and that you'll eat the whole thing.
Take a guess at how much more pizza you'd get with your order.
A slice? Half a pizza? Twice as much?

Here's the part I find interesting. **Can you figure it out if you've forgotten
the formula for the area of a circle?**

## Throw away the pizzas

Keep the boxes.

Imagine each pizza fits snugly in its square box, touching all four sides.
Take a picture of the open medium box from above and zoom in until the box
is the size of the large one. What happens to the pizza?

It fits the large box perfectly. So whatever fraction of the cardboard was
covered in grease in the first box, the same fraction is covered in the second.
I have no idea what that fraction is. I don't care. It's the same!

![Each little square is 5 cm on a side. Count the squares, corners and all.](/images/pizza/boxes.svg)

Each medium box has $6 times 6 = 36$ squares. The large has $7 times 7 = 49$.
So the two mediums give us

$$
(36 + 36) / 49 = 72/49 approx 1.47
$$

times as much pizza. **Almost 47% more.** If you ordered the large, I could
give you the equivalent of your entire pizza out of my two mediums and still
have almost four of your big slices left for myself.

## A mathematician's lament

In the "Mathematics and Culture" chapter of
[*A Mathematician's Lament*](https://www.blpress.org/books/a-mathematicians-lament/),
Paul Lockhart asks a question that should sound familiar by now.
How much of a rectangular box does this triangle cover?

![The base spans the bottom of the box. The tip sits off-center on the top edge.](/images/pizza/triangle.svg)

Here's a hint. Slide the tip all the way to the top left corner. Easy.
The diagonal cuts the rectangle in half. Now slide the tip back.
Why should the answer stay the same?

Lockhart draws one more line, straight down from the tip to the base.

![Pull the two rectangles apart. Each diagonal cuts its rectangle in half.](/images/pizza/triangle-proof.svg)

The orange triangle covers half the little rectangle and the green one
covers half the big rectangle. Put them back together and you've got
**half the box**, wherever you put the tip along the top.

That little line is what gets lost when we teach the formula first.
As Lockhart puts it in [the original essay](https://crowduck.ca/LockhartsLament.pdf#page=5),

> I'm complaining about the lack of mathematics in our mathematics classes.

I could quite easily do the same thing with the pizzas. Put "Area of a Circle"
at the top of a worksheet, give you the formula, and ask you to plug in 15
and 17.5. Hell, I could even put the Domino's ad on the worksheet and call it
a real-world application of mathematics.

Who in their right mind would think of looking at the boxes then?

And if a kid did, would I give them full marks for solving a problem on
the area of a circle without ever finding the area of a circle?

## How big would the large have to be?

Let's give the guy making the large pizza a chance. He can make it as big
as he likes, keeping the thickness the same. When are we even?

Call the radius of a medium $r$ and that of the large $R$. The sides of the
boxes are $2r$ and $2R$. We want one box with as much cardboard on the bottom
as the other two combined.

$$
(2R)^2 = 2(2r)^2
$$

So $R = sqrt(2) r$. Below that, take the two mediums. Above it, take the large.
The same ratio works for diameters. Our 30 cm mediums tie a pizza about
**42.43 cm** across.

Now look at the medium box again. Can you find a line exactly that long
on the box itself?

Measure it **diagonally**. That's the diameter you want.[^pythagoras]

[^pythagoras]: The diagonal is the hypotenuse of a right triangle with two
    30 cm legs. By the Pythagorean theorem its length is $sqrt(30^2 + 30^2)$.
    What if you ordered a 30 cm pizza and a 40 cm pizza instead?
    Try drawing a rectangular box.

## How greasy is the box?

We got away with ignoring the fraction of the box covered by the pizza.
Now it's bugging me. How much of the box *is* covered?

Get a pizza cutter. Start at the edge and cut off the crust in one piece.
You'll have a ring. Snip it open and straighten it out.
Do the same to what's left of the pizza. Keep going until you get to the center.

There's a slight problem with this procedure, besides what you've done to dinner.
The outside of each ring is longer than the inside. Try straightening a thick
crust and it'll tear. So cut thinner rings.

How far is it around the pizza halfway out from the center? Half as far
as it is around the edge. A quarter of the way out? A quarter as far.

Let's draw those distances. Put a dot on a piece of paper for the center
of the pizza. Go down 1 cm and draw a line to the right as long as the
circumference of a circle of radius 1 cm. Go down another centimeter and
do the same for a radius of 2 cm. Keep going, lining up the left ends.

![The outermost ring becomes the base. The widths of all the rings add up to the radius.](/images/pizza/rings.svg)

Follow the dark orange ring. Its inner edge gives us the top of the
bottom trapezoid and its outer edge gives us the base. Since
the circumference grows in proportion to the radius, the right ends of
all those lines fall on a straight line. The drawing is **exactly a triangle**.

Now go back to the pizza cutter. If we treat each thin ring as a rectangular
strip, the stack has a staircase where the drawing has a slope. The thinner
we cut the rings, the smaller the steps. In the limit, the stack fills
the triangle.

Its height is $r$ and its base is the distance around the pizza.
We call the ratio of that distance to the diameter $pi$, so the base is $2 pi r$.

And we just saw how much of a rectangle a triangle occupies!

$$
A(r) = 1/2 (2 pi r) r = pi r^2
$$

There's our formula. Divide by the area of the box, $(2r)^2$, and we finally
know that the pizza covers $pi/4$, or about **78.5%** of the cardboard.

## You left the crust

I made an assumption about you earlier. Go look at your plate.
If there's a pile of crusts on it, we solved the wrong problem.

Let's call the bare rim of dough the *crust* and assume it's the same width
$w$ on every pizza. Suppose the cheese covers everything inside that rim.
Which order gives you more cheese-covered area?

Well, we have two smaller pizzas of radius $r-w$ and one of radius $R-w$.
We've already solved this problem. They tie when

$$
R - w = sqrt(2) (r - w).
$$

Here's the funny thing. Take a centimeter off each radius and the gap
between them stays exactly the same. But that gap is now a bigger fraction
of the smaller radius. Eventually the big pizza can win.

Collect the terms with $w$ on one side and we get

$$
w = (sqrt(2) r - R) / (sqrt(2) - 1).
$$

For our medium and large, the crust would have to be about **8.96 cm** wide
for the large to catch up. That's a pretty depressing pizza.

Fortunately, Domino's also makes a 40 cm pizza called the *Giga*.
Let's put that up against our two mediums, again imagining equal prices.
This time they tie at **2.93 cm**. With a thinner crust, the two mediums
give you more cheese-covered area. With a thicker one, take the Giga.

Try a 3 cm crust. Can you tell just by looking which order wins, and by how much?

![The same 3 cm rim leaves 12 cm of cheese from the center of each medium and 17 cm on the Giga.](/images/pizza/crust-comparison.svg)

Follow the black line on a medium. From the center to the edge of the pizza
is $30/2 = 15$ cm. Stop 3 cm short of the edge and you've got $15 - 3 = 12$ cm
of cheese. That's the radius we want in $A = pi r^2$.

One medium gives us $pi times 12^2 = 144 pi$ square centimeters of cheesy
pizza. We ordered **two**, so we get

$$
2 times 144 pi = 288 pi approx 904.78 "cm"^2.
$$

On the Giga, it's $40/2 = 20$ cm from the center to the edge. Take off
the same 3 cm of crust and we're left with a radius of $20 - 3 = 17$ cm.

$$
pi times 17^2 = 289 pi approx 907.92 "cm"^2.
$$

Wait a minute. Both areas are multiples of $pi$. We could have put the
calculator away and just compared $2 times 12^2 = 288$ with $17^2 = 289$.
They differ by **one**!

So the Giga wins by $289 pi - 288 pi = pi$ square centimeters. How much
pizza is that? Well, $pi = pi times 1^2$. That's a tiny pizza with a
radius of 1 cm, just **2 cm across**.

And if you love crust? Counting the whole pizza, the mediums are ahead by
$pi (2 times 15^2 - 20^2) = 50 pi$ square centimeters. Yet they're short
$pi$ in cheese-covered area. So they must have $51 pi$ square centimeters
more crust. Take the mediums and you trade one tiny disk of cheesy pizza
for **51 disks of crust** of exactly the same size.

![One disk of cheesy pizza for three rows of seventeen disks of crust. Each disk is 2 cm across.](/images/pizza/crust-trade.svg)

How much do you have to dislike crust to turn that down?[^trade]

[^trade]: If a square centimeter of crust is worth more to you than $1/51$
    of a square centimeter of cheesy pizza, take the mediums. At exactly
    $1/51$ you're indifferent. This assumes the last bite is worth as much
    to you as the first, which might be the most ridiculous assumption in this post.

## Where did the cheese go?

Why do the mediums lose their advantage so quickly? Imagine the pizza maker
backs off another millimeter with the cheese. Where did that millimeter go?

All the way around **two** pizzas.

Look back at the rings. At the very beginning the two mediums have a combined
$60 pi$ cm of edge. The Giga has $40 pi$ cm. The same little movement costs
the mediums about 50% more cheese-covered area to start with.

Can we describe the loss at *any* crust width? Call the remaining cheese-covered
area on one pizza $C(w)$. If the rim grows by a tiny amount $h$, we lose
one thin ring of cheese.

![Snip the green ring and straighten it out. I've exaggerated its thickness so you can see it.](/images/pizza/crust-ring.svg)

The strip has width $h$ and length approximately $2 pi (r-w)$. Multiply
the two to get the area we lost, then divide by $h$ to get the loss per
centimeter of extra crust.

$$
(C(w+h) - C(w)) / h approx -2 pi (r-w).
$$

Let $h$ go to zero. The approximation becomes exact.

$$
(d C) / (d w) = -2 pi (r-w), quad C(0) = pi r^2.
$$

We just stumbled upon a **differential equation**. It tells us how fast we're
losing cheese and how much we started with. We even know its solution,
$C(w) = pi (r-w)^2$, for $0 <= w <= r$.

Read it backwards. Start with a dot of cheese in the center and spread it
outwards. **The rate at which a circle gains area as its radius grows is
its circumference.** It's the next ring.

## One last thing

I've been staring at $288$ and $289$.

Can you find two *bigger* whole numbers to replace $12$ and $17$ so that
the difference is still exactly one, but this time the two smaller pizzas win?[^pell]

[^pell]: We've stumbled upon [Pell's equation](https://en.wikipedia.org/wiki/Pell%27s_equation).
    Call the radii of the cheesy parts $a$ and $b$. With $a = 12$ and
    $b = 17$, we got $b^2 - 2a^2 = 1$.
    For the two smaller pizzas to win by the same margin, we need
    $b^2 - 2a^2 = -1$. That's the *negative Pell equation*.

I have absolutely no practical use for the answer to this question.

I think Lockhart would be pleased.
