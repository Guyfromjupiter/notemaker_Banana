=================================================================================================
oder = Panda Supremacy
date of creation = 06/12/2026
date of modification = 06/12/2026
=================================================================================================


## basic functionality

basic idea of this algorithm

this is a pragmatic algorithm, using the common convention of human speech
And wisdom i gained from countless lectures there are few words that are spoken
before delivering something important, when explaining something lines are of larger length,
an explanation start with question, and if the line has number, VIOLA,
that is someone explaining stuff., using re and list of these phrases we assign
line a info marks, we set a threshold of for example 5, any lines with higher marks
will be written into a summary jsonl and be sent to llm, lessning task on it.

## Dynamic Window Boundaries

natural pause/ gap
- next start - current end > 1.5 sec
sentence boundary
- hit a sentence end once window is already written a healthy range
topic / score drop
- if a window has built up strong infor and next is filler then close the window


## information mark scorer criteria
### positive
- if dedicated phrase found then 3 marks
- if question mark then 2
- if numbers then 2
- mid sentence capital 2 marks
- word count larger then 25 = 1 marks
### negative
- word count smaller then 8 then -2
- repetition then -2

