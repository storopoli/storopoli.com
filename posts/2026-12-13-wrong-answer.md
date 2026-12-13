---
title: The Information Content of a Wrong Answer
date: 2026-12-13
author: Jose Storopoli
description: "You suspect one of your students copied from another. You've got both answer sheets. Do you need the answer key?"
tags: [probability, math]
published: true
---

Let's say you're a professor and you suspect that one of your students
copied from another on a multiple choice exam. I give you both answer sheets.

Do you need the answer key?

I was reading [this article in *Metrópoles*](https://www.metropoles.com/colunas/mirelle-pinheiro/gabaritos-identicos-no-cnu-pf-diz-que-e-como-ganhar-18-mega-senas)
about four people who took the 2024 *Concurso Público Nacional Unificado*
(CNU) here in Brazil to become federal labor inspectors. They gave the same
answers to all 20 questions in the morning and to 48 of the 50 questions
in the afternoon. They even made the same mistakes.[^identical]

[^identical]: The headline says the answer sheets were identical. A little
    further down we find out that on two questions one of the four candidates
    disagreed with the other three.

The article quotes the Brazilian Federal Police putting the probability of
the four candidates having the same pattern of right and wrong answers by
chance at $1.5 times 10^(-146)$. The headline compares it to winning the
*Mega-Sena*, the Brazilian lottery, 18 times in a row.

The article doesn't show how the police got that number.[^police]
I can get pretty damn close by answering a different question.

[^police]: The [federal prosecutors' account of the investigation](https://www.mpf.mp.br/o-mpf/unidades/pr-pb/noticias/mpf-denuncia-45-pessoas-por-esquema-de-fraude-em-concursos)
    specifically mentions candidates picking the same *wrong alternatives*.
    It also describes how the group allegedly got hold of the exams and
    sent out the answers ahead of time.

## What did the first guy answer?

Pick four people before looking at anybody's answer sheet. Give them
the same version of the exam. There are [five alternatives](https://www.gov.br/gestao/pt-br/concursonacional/caderno-de-provas/tarde/prova-12-gabarito-2-trabalho-e-saude-do-servidor-tarde.pdf)
per question. Have each of the four pick one at random, independently
and with equal probability.

What's the probability that they all pick the same one?

Well, the first guy can pick whatever he wants. The other three have
to pick what he picked. So we have $1/5 times 1/5 times 1/5 = 1/125$.
Do this independently for all 70 questions and we get

$$
(1/125)^70 approx 1.65 times 10^(-147).
$$

I'm off by an order of magnitude. And I've just calculated the probability
that all four would agree on **all 70 questions**. We already know they
disagreed on two.

Go back to the wording *Metrópoles* attributes to the police. What
would it take to get the same *pattern of right and wrong answers*?
Suppose the correct answer is A and our four guys picked B, C, D and E.
Give me their grades on that question and I see four zeros. Give me
their answer sheets and **no two of them agree**.[^pattern]

[^pattern]: If we take the wording literally, what's the probability of
    getting the same pattern by guessing? With one right answer per
    question, either all four get it right or all four get it wrong.
    That's $(1/5)^4 + (4/5)^4 = 0.4112$ per question. For all 70 we get
    $0.4112^70 approx 9.63 times 10^(-28)$. I wouldn't bet on either of
    my calculations being the one the police did.

Now suppose I tell you all four got all 70 questions right. What's the
probability their answer sheets are identical? Assuming they took the
same version of the exam and there's one right answer per question, it's
**one**. I didn't even have to tell you whether they studied or cheated.

So much for my $1.65 times 10^(-147)$. If a student tells me he worked
out the answers himself, what business do I have calculating the
probability that four people guessing blindly would agree?

## You copied from me

Sorry, you've just been demoted from professor to student.
You're sitting next to me. I circled B on the first question. So did you.

Suppose that, working on your own, you have a 90% probability of getting
each question right. Whenever you get one wrong you're equally likely to
pick any of the four wrong alternatives. So each one gets $0.1/4 = 0.025$.

If B is right, what's the probability you'd give the same answer I did?
90%. If B is wrong? **2.5%**.

Let's compare two hypotheses. Under $H_0$ you answered the question on
your own, independently of me. Under $H_1$ you copied my answer, and
I'll give you the benefit of the doubt that you know how to copy a letter.

Given that I answered B, how much more likely are we to see a B on your
answer sheet under $H_1$ than under $H_0$? This ratio is called a
[**Bayes factor**](https://en.wikipedia.org/wiki/Bayes_factor).

If I got it right,

$$
"BF" = 1/0.9 approx 1.11.
$$

If I got it wrong,

$$
"BF" = 1/0.025 = 40.
$$

Don't we need to multiply by the probability of *me* picking B as well?
Go back to the first guy. I'm the first guy. Whether you peeked at my
exam or not has no bearing on what I circled. The probability of me
picking B would show up in both the numerator and the denominator and
cancel out.

How many questions would we have to get right together to get as much
evidence for copying as we got out of that one wrong B?

Assuming independence across questions, we can multiply the Bayes factors.
So we want to solve for $n$ in

$$
(1/0.9)^n = 40.
$$

Taking the logarithm on both sides,

$$
n = (log 40) / (log (1/0.9)) approx 35.01.
$$

At 90% accuracy, **one shared wrong answer is worth about 35 shared
right answers**.[^guessing]

[^guessing]: Try it with a 50% chance of getting each question right.
    One shared wrong answer is now worth three shared right answers.
    And if you're back to guessing, each letter has probability $1/5$.
    Any match gives you a Bayes factor of 5.

Let's give the same exam to 10,000 students just as good as you are,
all working on their own. Pick 35 questions I got right. How many of
those students would I expect to get all 35 right?

$$
10","000 times 0.9^35 approx 250.
$$

Now forget those 35 questions. Give me **one** question I got wrong.
I circled B. Out of the same 10,000 students I'd expect 1,000 to get
it wrong. How many of those 1,000 would also circle B?

$$
(1","000) / 4 = 250.
$$

Either way, about 250 out of 10,000 students would match me on their
own. That's **one in 40**. And if they all copied my answers?
All 10,000 would match me.[^copy] There's our Bayes factor again,
$(10","000)/250 = 40$.[^prior]

[^prior]: A Bayes factor of 40 multiplies your prior *odds* by 40.
    If you started with odds of 1 to 1,000 for copying, you end up
    with odds of 40 to 1,000, i.e., a posterior probability of
    $40/1040 approx 3.85\%$. Feel free to supply your own prior.

[^copy]: What if you disagree with me on a single question? If my hypothesis
    is that you copied *every single answer* perfectly, you've just
    falsified it. I'd need a different model for a student who only
    looks over my shoulder when he's stuck.

## What did the professor throw away?

Suppose the professor threw away our answer sheets and kept only our
grades on each question. On the 35 questions we both got right he lost
nothing. If there's only one right answer, he knows we circled the same
letter on each of them.

On the one we both got wrong he's got two zeros. If you copied from me,
you were bound to get it wrong. On your own you had a 10% chance. Our
Bayes factor for that question went from 40 to $1/0.1 = 10$. The other
factor of 4 is in the garbage can. Of the 1,000 students who got a zero
we'd expect only 250 to have picked B.

Come to think of it, why should the four wrong answers be equally popular?

## How much did we pay for the pizza?

Suppose we come across this question on the exam.

> I raise the price of a pizza by 20% and then give you a 20% discount.
> How much of the original price do you pay?
>
> **A**. 96%\
> **B**. 100%\
> **C**. 17%\
> **D**. 3%\
> **E**. 42%

If we both picked B, I have a pretty good idea of how we got there.[^pizza]
I'd be much more interested in how the hell the two of us ended up
paying 3% for our pizza (answer D).

[^pizza]: Start with 100 bucks. I raise the price to 120 and give you
    a discount of 24. Did you take 20% off the original 100 instead?

Let's give the pizza question to our 10,000 students. Suppose 9,000 picked A,
970 picked B and 10 each picked C, D and E. Using those frequencies to
estimate your probabilities, a shared A gets me a Bayes factor of 1.11.
A shared B gets me about 10.3. A shared D gets me **1,000**.

B and D get you the same zero. But for every student who picked D,
97 picked B. That's why a shared D gives us 97 times the Bayes factor
of a shared B. Now suppose the next question is so hard that
only 10 of our 10,000 students get it right. What do we get if we
both pick the **right** answer? The same Bayes factor of 1,000.

**The rarer the answer we share, the more information it gives us
about copying.** To get the Bayes factor for D, count how many of the
10,000 students picked D and divide 10,000 by that number.[^search]

So, do you need the answer key? No. But when I handed you those two
answer sheets at the beginning, you should've asked me for the rest
of the pile.

[^search]: And please pick the two students you suspect *before* you
    go through the pile. If I circled D and you go looking for somebody
    who circled D to accuse of copying from me, I've just given you
    ten innocent people to choose from.

## Who's claiming coincidence?

Go back to the $1.5 times 10^(-146)$. According to the police, that's
the probability of the four candidates getting the same pattern
"by coincidence". They call it "absolutely incompatible with any
random event". The article's subheadline says the coincidence is
"mathematically impossible".

I believe it. I got pretty much the same number out of four guys picking
letters at random. But is any of the four candidates going to tell the
judge they picked their letters at random? They're going to say they
studied. And we've seen what happens when four people who studied get
everything right. Their answer sheets are identical with probability one.

A Bayes factor takes two hypotheses. The police have fraud for $H_1$.
For $H_0$ they went with the one hypothesis nobody is going to defend.
Put "they studied" in its place and all the answers the four of them
got right together are worth next to nothing.

There's a second problem, and the lottery in the headline is a good
way to see it.[^megasena] The last person to win the *Mega-Sena* beat
odds of 1 in 50 million. Do you think there's a 1 in 50 million chance
that the winner is honest? The probability of winning if you're honest
is one number. The probability that you're honest if you won is another,
and that's the one the reader takes home from the headline. Mixing them
up is called the [prosecutor's fallacy](https://en.wikipedia.org/wiki/Prosecutor%27s_fallacy).

[^megasena]: There are $50","063","860$ ways to pick six numbers out
    of 60. Win 18 times in a row with one ticket each and you're at
    $2.6 times 10^(-139)$. To get down to $1.5 times 10^(-146)$ you'd
    need most of a 19th.

So where's the evidence? In a detail the article mentions twice and
never counts. The four candidates **made the same mistakes**. How many?
Which letters did they circle, and how many of the other candidates
circled them too? The article doesn't say.[^fraud]

[^fraud]: It does say that the police found messages showing one of
    the four got the answers before the exam. I'd take that over
    146 zeros.
