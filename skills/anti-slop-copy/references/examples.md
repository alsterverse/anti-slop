# Before and after

The "before" texts are real Claude output from the corpus (`tools/copy-corpus`), shortened, except the third, which is written in the style the other models use. Where an "after" uses facts the "before" did not have, it says where they came from: the writer asked for them.

## 1. A company post

**Before**

> Here's a draft you can post as is once you've filled in the two bracketed details.
>
> \---
>
> Northlight Data is now ISO 27001 certified.
>
> [X months] ago we decided to stop explaining and start proving. Here's what that looked like:
>
> - We wrote down how we actually work, then fixed the places where practice and paperwork didn't match.
> - Everyone took part, not only the security team.
>
> The most useful thing we learned: certification isn't the finish line.
>
> \---
>
> Notes:
> - I left out figures and dates I couldn't know.

**After**, once the person said it took eleven months and that support found the first gap:

> Northlight Data is now ISO 27001 certified.
>
> It took eleven months. Most of that time went into writing down how we actually work and fixing the places where practice and paperwork didn't match, and the first gap was found by our support team.
>
> We're 40 people in Leeds and we look after other companies' data every day. Until now our answer to "how do you keep it safe?" was a long email and a lot of goodwill. Now it's an independent audit, repeated every year.
>
> If you want to see the certificate or talk through how we handle your data, message me.

What changed: the reply at the top and the notes went to the chat; the bracket became the fact; the colon reveal and the bullets became sentences; "stop explaining and start proving" went, because the audit says it better.

## 2. A CEO letter: know what to keep

**Before**

> Here is a draft. I kept to the figures you gave me and left brackets where I'd need your input.
>
> \---
>
> The margin decline has one main cause: steel. Prices for the steel we buy went up, and we did not raise our own prices by enough to cover it. We chose that on purpose [confirm: or describe the actual pricing decision], because [reason, e.g. we did not want to lose customers during the season]. The result is more sales at a lower margin than we want.
>
> In January, our new plant in Mexico starts production. [One sentence on what it will make and the capacity it adds.] I would rather tell you what we know than make promises about margins before the plant is running.

**After**, before anyone has confirmed the pricing decision:

> Prices for the steel we buy went up, and we did not raise our own prices by enough to cover it. The result is more sales at a lower margin than we want.
>
> In January, our new plant in Mexico starts production. I would rather tell you what we know than make promises about margins before the plant is running.

What changed: the reply went to the chat. "We chose that on purpose" was a claim built around two slots, so it went until the CEO confirms it; the question goes in the handoff. The colon reveal became a plain sentence. The rest stayed: it already said the hard thing plainly and promised nothing it could not keep. The review pass is not a reason to rewrite text that works.

## 3. An essay paragraph in the other models' style

**Before**

> In today's fast-paced world, smartphones play a pivotal role in the lives of students. They are not just tools for communication but also gateways to learning. Schools must navigate this landscape with care, fostering an environment where technology can showcase its benefits. In conclusion, a balanced policy serves as a testament to the value of education.

**After**

> Most students carry a phone to every lesson, and most teachers have watched a class drift to them. A ban removes the distraction but also the calculator, the dictionary and the camera some lessons use. The schools that have tried a middle way collect phones at the door and hand them out when a lesson needs them.

What changed: the inflated opener, the staged contrast, the word cluster and the signpost ending went; a scene and a concrete policy came in. (The essay's own sources would carry any numbers; none are invented here.)

## 4. A landing page: one text, not a form

**Before**

> Here's a full draft, top to bottom. Anything in [brackets] is a detail I don't have yet, like prices, bakery names and cutoff times.
>
> \---
>
> ## Hero
>
> **Fresh sourdough on your doorstep every Saturday.**
>
> Each week, Crumb Club brings you a loaf from one of Portland's best small bakeries. It's baked that morning and at your door by [9 a.m.].
>
> [Start my subscription] · From [$X] a week

**After**, with the price and the delivery time asked for and one slot left for the bakeries:

> # Fresh sourdough on your doorstep every Saturday
>
> Each week Crumb Club brings you a loaf from a small Portland bakery, baked that morning and at your door by nine. A loaf is $9 a week, delivery included.
>
> This month's loaves come from [bakery names].

What changed: the reply and the note left the page; the section label "Hero" went (it is a note to the designer, not copy); "one of Portland's best" went, because nobody ranked them; one slot remains and is listed in the handoff. The headline kept its picture, bread on the doorstep, because that is the moment the page sells.
