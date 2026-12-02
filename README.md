# Data Centric Programming Assignment 2026

- [Assignment Brief](dataset_assignment.md)

# Questions

Before I started I wanted my data to answer these questions:

1. Do longer practice sessions make a song sound better?
2. Is it better to play the full song or to practise parts of it?
3. Which songs did I get better at over time?
4. On which days of the week do I practise the most?

# Data Dictionary

Every row is one song practised in one session, so one day can have more than one row. On a day with no practice I wrote the date and `-` in every other column.

| CSV column | Name in database | Type | Units | How I measure it |
|---|---|---|---|---|
| Date | date | TEXT | dd/mm/yyyy in the CSV, yyyy-mm-dd in the database | The day of the session |
| Instrument | instrument | TEXT | – | The instrument I played. Always `Guitar` |
| minutes practiced | min_played | REAL | minutes | How long I practised the song. Written as minutes.seconds, so `3.58` means 3 min 58 s. The program turns it into minutes (3.97). `-` on a rest day |
| song to study | song | TEXT | – | The name of the song I practised |
| new song learned (y/n) | learned | TEXT | Yes / No | `Yes` if I can already play the song, `No` if I am still learning it |
| how it sounded (1-5) | sound_quality | INTEGER | 1 to 5 | My own rating of how it sounded: 1 = bad, 5 = very good |
| Song difficulty | difficulty | TEXT | – | How hard the song is for me |
| Song duration(min) | duration | REAL | minutes | How long the song is. Written as minutes.seconds, like the minutes column |
| Practise full song | full_prac | TEXT | Yes / No | `Yes` if I played the whole song, `No` if I only practised parts of it |

# Description of the project

I recorded every guitar practice session by hand from 20/10/2026 to 26/11/2026. For each session I wrote down:

- the song
- how long I practised it
- whether I know the song
- whether I played the full song or only parts
- how it sounded, from 1 to 5

The Python program cleans the data, puts it into a SQLite database and analyses it with SQL and pandas. It draws graphs with matplotlib and in the terminal with plotext. A menu lets the user explore the data and add a new session.

Data at a glance:

- 44 rows (after removing one duplicate)
- 38 practice sessions on 23 different days
- 7 songs
- 18.09 hours of practice in total

# Instructions for use

You need Python 3 with pandas and matplotlib. Anaconda already has both. Install plotext 5.3.2:

```
pip install plotext==5.3.2
```

Version 5.3.2 is required because plotext 6 removed `bar`, `plot` and `show`, which this program uses.

Run the program from the project folder, because it uses the relative paths `data/` and `images/`:

```
python scripts/main.py
```

Type the number of an option and press Enter. Type `0` to quit. In the graphs menu, each graph is shown in the terminal. Press Enter to go back, or type `w` to open it in a matplotlib window.

# How it works:

1. **Loading and cleaning.** `pandas.read_csv` reads `data/music_data.csv` and treats `-` as missing. The program then:
   - renames the long column names to short ones
   - converts the dates to `yyyy-mm-dd`
   - merges the two spellings of one song ("Alors on dance" → "Alors on danse")
   - turns the minutes.seconds times into minutes with `convert_min`
   - sets ratings outside 1–5 to empty
   - removes duplicate rows
2. **Database.** The cleaned rows go into a table called `practice` in `data/music.db` (SQLite). The table is rebuilt every time the program starts, so it always matches the CSV.
3. **SQL queries.** These use `WHERE`, `GROUP BY`, `ORDER BY`, `COUNT`, `SUM`, `AVG` and `LIKE`:
   - days without practice
   - the 5 longest sessions
   - practice per song
   - full song vs parts
   - search by song name

   The results are read into pandas with `pd.read_sql_query`. The search text is passed as a parameter (`?`), not glued into the SQL.
4. **pandas analysis.** The whole table is loaded into a DataFrame and the rest days are dropped. The functions are:
   - a summary
   - the longest session
   - first and last rating of every song
   - learned vs not learned
   - minutes per day of the week (`dt.day_name`)
   - the correlation between minutes and rating
5. **Graphs.** Each graph is drawn with matplotlib and saved to `images/`. The same graph is drawn with plotext so it shows in the terminal.
6. **Menu.** A `while True` loop with `match`, like the week 6 example. Input checks (`ask_number`, `ask_text`, `ask_choice`, `ask_date`, `ask_time`) keep asking until the input is valid, so bad input does not crash the program.
7. **Add today's row.** Option 13 asks for every column and shows the row. If you confirm, it adds the row to the CSV and the database, and the menu shows it straight away.

Main menu:

```
╔══════════════════════════════════════════════════╗
║                  MUSIC PRACTICE                  ║
╚══════════════════════════════════════════════════╝

  SESSIONS
  1. Print all               2. Search by song
  3. Longest sessions        4. Days without practice

  SONGS
  5. Practice per song       6. Progress of every song
  7. Full song or parts      8. Learned or not

  STATISTICS
  9. Summary                 10. Days of the week
  11. Minutes and rating     12. Graphs

  13. Add today's row        0. Quit
```

# Findings

### Overview

- I practised on **23 of the 38 days** between 20/10 and 26/11, for **18.09 hours** in total.
- The average rating was **3.21** out of 5.
- The longest session was **102 minutes** of Unravel on 25/10.

**Unravel** took almost half of all my practice time: 14 sessions and 498.94 minutes.

![Minutes per song](images/songs.png)

![Minutes per song (terminal)](images/songst.png)

![Minutes per day](images/days.png)

![Minutes per day (terminal)](images/dayst.png)

### 1. Do longer sessions make a song sound better?

**No.** The correlation between minutes and rating is **−0.12**, which is very weak and slightly negative. Longer sessions were often on songs I could not play yet, and those got low ratings.

![Minutes and rating](images/minutes_rating.png)

![Minutes and rating (terminal)](images/minutes_rating_t.png)

### 2. Full song or parts?

| Played | Sessions | Average minutes | Average rating |
|---|---|---|---|
| Full song | 19 | 15.26 | 3.79 |
| Parts | 19 | 41.87 | 2.63 |

Full-song sessions were shorter and sounded better. This **surprised me**, but it does not show that playing the full song makes me play better. I only played full songs once I knew them, and I practised parts of songs that were still hard for me. Learned songs show the same pattern:

| Learned | Average minutes | Average rating |
|---|---|---|
| Yes | 20.64 | 4.18 |
| No | 34.98 | 2.43 |

![Full song or parts](images/full_song.png)

![Full song or parts (terminal)](images/full_song_t.png)

### 3. Which songs did I get better at?

| Song | First rating | Last rating |
|---|---|---|
| Alors on danse | 1 | 4 |
| Unravel | 3 | 5 |
| Asturias | 1 | 2 |
| Kashmir | 1 | 2 |
| Crow | 4 | 4 |
| Pirates of the Caribean | 3 | 2 |

- **Alors on danse** improved the most.
- **Unravel** went from 3 to 5. It changed from "No" to "Yes" in the learned column on 25/10.
- **Pirates of the Caribean** got worse.

![Rating over time](images/ratings_over_time.png)

![Rating over time (terminal)](images/rating_over_time_t.png)

Most of my ratings are 3 or 4. Here is how often I gave each rating:

| Rating | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Sessions | 4 | 6 | 11 | 12 | 5 |

![How often each rating](images/rating_counts.png)

![How often each rating (terminal)](images/rating_counts_t.png)

### 4. Which days of the week?

| Day | Sessions | Total minutes |
|---|---|---|
| Monday | 2 | 54 |
| Tuesday | 4 | 136 |
| Wednesday | 10 | 228.96 |
| Thursday | 7 | 192 |
| Friday | 10 | 221.42 |
| Saturday | 3 | 95 |
| Sunday | 2 | 158 |

I practised most on **Wednesday** and **Friday** and least on **Monday**. Sunday has only 2 sessions, but they were long: 79 minutes on average.

![Days of the week](images/weekday.png)

![Days of the week (terminal)](images/weekdayt.png)

### Limits of my data

- **Only one person and 38 sessions**, so every result is a trend, not proof.
- **The ratings are my own opinion** of how it sounded, so they are subjective.
- **Instrument and Difficulty never changed:** every row is Guitar, and every session is Hard. These two columns could not answer anything.
- **The songs do not have the same number of sessions** (Unravel 14, Save your tears 1), so some songs count much more than others.

# Diary and reflection

What happened while collecting the data:

- **Gaps:** there is no row at all for 14–17/11, 19/11 and 21–24/11, and no data after 26/11. On 6 days I wrote a rest day with `-` (28/10, 5/11, 6/11, 8/11, 9/11, 10/11). I did not fill in the missing days later, because that would be made-up data.
- **A duplicate:** one session on 20/11 (Alors on danse, 23 minutes, rating 4) was written twice by mistake. The program removes it, so 45 rows in the CSV become 44.
- **Two spellings:** I wrote "Alors on dance" 6 times and "Alors on danse" once, so the program merges them.
- **Time format:** I wrote times as minutes.seconds (3.58), which is not a normal decimal number. The program has to convert it before any sum or average makes sense.
- **Columns I would change:** Instrument and Difficulty were always the same. Next time I would record something that changes, like the time of day or how tired I was.
- **Commits:** I committed the CSV on 15 different days between 22/10 and 29/11.

# Photos

>![Practising](images/practice1.jpg).

# List of files in the project

| Files | Source |
|-----------|-----------|
| data/music_data.csv | My own data, recorded by hand |
| scripts/main.py | Self written |
| images/*.png | Graphs made by main.py |
| data/music.db | SQLite database made by main.py |

# References
* Week 6 menu example from the course notes: [student_rec.py](https://github.com/skooter500/dcp26/blob/main/week6/student_rec.py)
* [pandas documentation](https://pandas.pydata.org/docs/)
* [matplotlib documentation](https://matplotlib.org/stable/)
* [sqlite3 in Python](https://docs.python.org/3/library/sqlite3.html)
* [plotext](https://github.com/piccolomo/plotext) for graphs in the terminal
* [ANSI escape codes](https://en.wikipedia.org/wiki/ANSI_escape_code) for the colours in the menu

# Use of AI

- **DATA** no AI was used to record data

- **CODE** AI twas o write comments for functions and for some general questions like how to imrove code readability
# What I am most proud of in the assignment
I am most proud of my data gathering process, for me it was really hard to gather all the data every day mainly because i am little bit lazy.

# What I learned
Better understanding of matplotlib and sqllite3
