# DemiDec-AcDec-Test-Generation

Imports DemiDec Focus Quizzes into Canvas for Academic Decathlon teachers.

**Live:** https://demidecacdectestgeneration-1947b6814faa.herokuapp.com/

## Impact
Used to load 3,600+ questions into Canvas so far.

## How it works
1. Upload a DemiDec Focus Quiz through the browser interface.
2. The app parses the questions and answer choices.
3. It creates the quiz directly in the teacher's Canvas course through the Canvas API.

## Tech
Python, [canvasapi](https://github.com/ucfopen/canvasapi), HTML, CSS, JavaScript

## Setup
Generate a Canvas access token under Account → Settings → New Access Token, then paste it into the app along with your course ID.
Use that along with your Focus Quiz test and answer key. It should take roughly 13-15 minutes per set of 40 quizzes.

