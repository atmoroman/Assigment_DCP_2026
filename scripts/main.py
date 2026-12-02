# my guitar practice data: cleaning, SQLite, pandas analysis, graphs and a menu
import pandas as pd
import matplotlib.pyplot as plt
import plotext as plx
import sqlite3
import os
from datetime import datetime

#colors for the terminal, END changes it back to normal
BLUE = "\033[94m"
RED = "\033[91m"
BOLD = "\033[1m"
END = "\033[0m"

# turn a time written as minutes.seconds into minutes, e.g. 3.58 (3 min 58 s) -> 3.97
def convert_min(time: float | pd.Series) -> float | pd.Series:
    whole_min = time // 1
    seconds = (time - whole_min) * 100
    return round(whole_min + seconds / 60, 2)

#-------------------------------------------------------------LOAD AND CLEANING
df = pd.read_csv("./data/music_data.csv", na_values="-")


print(df.head())
print(df.info())
print(df.describe())
print(df.columns)
#   column names are to long so we rename them
#   there are some days where i hadn't played so we need to remove them
#   because of " - "pandas can't read some colums as integers 
#   date is in incorrect format so we will change it

df.columns = ["date", "instrument", "min_played", "song", "learned", "sound_quality", "difficulty", "duration", "full_prac"]
df["date"] = pd.to_datetime(df["date"], format="%d/%m/%Y")
df["date"] = df["date"].dt.strftime("%Y-%m-%d") #convert it into object for better transfer into SQL
df.info()


print(df["song"].value_counts())
# alors on danse have 2 different names so we need to make them similiar

df["song"] = df["song"].replace({"Alors on dance": "Alors on danse"})
print(df["song"].value_counts())

print(df.head(45))
#min_played is in minutes but sometimes there is 3.58 which means 3 minutes 58 seconds we need to conver them into minutes

df["min_played"] = convert_min(df["min_played"])
df["duration"] = convert_min(df["duration"])
print(df.head(45))

#now we need to check if there are sound_quality outside fro the range 1-5
bad = (df["sound_quality"] < 1) | (df["sound_quality"] > 5)
print(df[bad])
df.loc[bad, "sound_quality"] = None
#there are 0 values outside of the range 1-5


#there are 1 duplicate found which was written by my mistake so we need to remove it
print(df[df.duplicated()])
df = df.drop_duplicates()
print("Num of duplicates after cleaning: ",df.duplicated().sum())


#now data is prepared for insertion into SQL


#-------------------------------------------------------------SQL CONNECTION

conn = sqlite3.connect("data/music.db")
cursor = conn.cursor()
cursor.execute("DROP TABLE IF EXISTS practice")



cursor.execute("""CREATE TABLE practice (
    id INTEGER PRIMARY KEY,
    date TEXT NOT NULL,
    instrument TEXT,
    min_played REAL,
    song TEXT,
    learned TEXT,
    sound_quality INTEGER,
    difficulty TEXT,
    duration REAL,
    full_prac TEXT
)""")

rows = []
for i, row in df.iterrows():
    rows.append((row["date"], row["instrument"], row["min_played"], row["song"],
                row["learned"], row["sound_quality"], row["difficulty"],
                row["duration"], row["full_prac"]))

cursor.executemany("""INSERT INTO practice
    (date, instrument, min_played, song, learned, sound_quality, difficulty, duration, full_prac)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""", rows)
conn.commit()

cursor.execute("SELECT COUNT(*) FROM practice")
print("Rows in the database:", cursor.fetchone()[0])

#-------------------------------------------------------------SQL QUERIES
# days where i didn't practise
def rest_days(conn: sqlite3.Connection) -> None:
    result = pd.read_sql_query("SELECT date FROM practice WHERE min_played IS NULL", conn)
    print(result.to_string(index=False))

# 5 longest sessions
def top_sessions(conn: sqlite3.Connection) -> None:
    result = pd.read_sql_query("SELECT date, song, min_played FROM practice ORDER BY min_played DESC LIMIT 5", conn)
    print(result.to_string(index=False))

# practise per song
def practice_per_song(conn: sqlite3.Connection) -> None:
    result = pd.read_sql_query("""SELECT song, COUNT(*) AS sessions,
                                         ROUND(SUM(min_played), 2) AS total,
                                         ROUND(AVG(sound_quality), 2) AS rating
                                    FROM practice
                                    WHERE min_played IS NOT NULL
                                    GROUP BY song
                                    ORDER BY rating DESC""", conn)
    print(result.to_string(index=False))

# played full song or parts
def full_song_or_parts(conn: sqlite3.Connection) -> None:
    result = pd.read_sql_query("""SELECT full_prac, COUNT(*) AS sessions,
                                         ROUND(AVG(min_played), 2) AS avg_min,
                                         ROUND(AVG(sound_quality), 2) AS rating
                                    FROM practice
                                    WHERE min_played IS NOT NULL
                                    GROUP BY full_prac
                                    ORDER BY rating DESC""", conn)
    print(result.to_string(index=False))

# search by song
def search_song(conn: sqlite3.Connection) -> None:
    text = ask_text("Song to search: ")
    result = pd.read_sql_query("""SELECT date, song, min_played, sound_quality
                                    FROM practice
                                    WHERE song LIKE ?
                                    ORDER BY date""", conn, params=("%" + text + "%",))
    if result.empty:
        print(RED + "Nothing found" + END)
    else:
        print("Sessions found:", len(result))
        print(result.to_string(index=False))


#-------------------------------------------------------------PANDAS ANALYSIS
df = pd.read_sql_query("SELECT * FROM practice", conn, parse_dates=["date"])
played = df.dropna(subset=["min_played"])   #without the rest days

# summary of all sessions
def summary(played: pd.DataFrame) -> None:
    print("Sessions:", len(played))
    print("Days practised:", played["date"].nunique())
    print("Total hours:", round(played["min_played"].sum() / 60, 2))
    print("Average rating:", round(played["sound_quality"].mean(), 2))

# longest session
def longest_session(played: pd.DataFrame) -> None:
    longest = played.loc[played["min_played"].idxmax()]
    date = longest["date"].strftime("%Y-%m-%d")
    print("Longest session:", longest["min_played"], "minutes,", longest["song"], "on", date)

# first and last rating of every song
def song_progress(played: pd.DataFrame) -> None:
    ratings = played.sort_values("date").groupby("song")["sound_quality"]
    result = pd.DataFrame({"sessions": ratings.count(), "first": ratings.first(), "last": ratings.last()})
    result["change"] = result["last"] - result["first"]
    print(result.sort_values("change", ascending=False))

# songs that are learned and songs that are not
def learned_or_not(played: pd.DataFrame) -> None:
    print(played.groupby("learned")[["min_played", "sound_quality"]].mean().round(2))

# minutes for each day of the week
def by_weekday(played: pd.DataFrame) -> None:
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    weekday = played["date"].dt.day_name()
    #groupby sorts by alphabet so reindex puts the days in order
    print(played.groupby(weekday)["min_played"].agg(["count", "sum", "mean"]).reindex(days).round(2))

# do longer sessions have better rating
def correlation(played: pd.DataFrame) -> None:
    print("Correlation of minutes and rating:", round(played["min_played"].corr(played["sound_quality"]), 2))



#-------------------------------------------------------------GRAPHS

# saves the matplotlib picture and shows the plotext graph in the terminal
def display_graph(title: str, xlbl: str, ylbl: str, file: str) -> None:
    plt.title(title)
    plt.xlabel(xlbl)
    plt.ylabel(ylbl)
    plt.tight_layout()
    plt.savefig("images/" + file)

    clear()
    plx.title(title)
    plx.xlabel(xlbl)
    plx.ylabel(ylbl)
    plx.theme("clear")
    plx.plotsize(100, 26)
    plx.show()
    plx.clear_figure()   #next graph starts empty

    if input("\nPress Enter to go back or type w to open the window: ").strip().lower() == "w":
        plt.show()
    plt.close()

# graph of minutes practised per song
def graph_songs(played: pd.DataFrame) -> None:
    totals = played.groupby("song")["min_played"].sum().sort_values()
    plt.figure()
    plt.barh(totals.index, totals.values)
    plx.bar(totals.index, totals, orientation="horizontal", width=0.5)
    display_graph("Minutes practised per song", "Minutes", "Song", "songs.png")

# graph of minutes practised per day
def graph_days(played: pd.DataFrame) -> None:
    totals = played.groupby("date")["min_played"].sum()
    plt.figure(figsize=(10, 5))
    plt.bar(totals.index, totals.values)
    #plotext puts bars next to each other so days without practice are added as 0
    all_days = totals.asfreq("D", fill_value=0)
    plx.bar(all_days.index.strftime("%d/%m"), all_days)
    display_graph("Minutes practised per day", "Date", "Minutes", "days.png")


# graph of minutes practised by day of the week
def graph_weekdays(played: pd.DataFrame) -> None:
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    weekday = played["date"].dt.day_name()
    totals = played.groupby(weekday)["min_played"].sum().reindex(days)
    plt.figure()
    plt.bar(totals.index, totals.values)
    plx.bar(totals.index, totals)
    display_graph("Minutes practised by day of the week", "Day", "Minutes", "weekday.png")



# graph of how it sounded over time for the 4 songs with most sessions
def graph_ratings_over_time(played: pd.DataFrame) -> None:
    top_songs = played["song"].value_counts().head(4).index
    colors = ["tab:blue", "tab:orange", "tab:cyan", "tab:red"]
    plt.figure(figsize=(10, 5))
    for song, color in zip(top_songs, colors):
        one_song = played[played["song"] == song].sort_values("date")
        plt.plot(one_song["date"], one_song["sound_quality"], marker="o", color=color, label=song)
        plx.plot(one_song["date"].dt.strftime("%d/%m/%Y"), one_song["sound_quality"],
                 marker="braille", color=color.replace("tab:", ""), label=song)
    plt.legend()
    plt.xticks(rotation=45, ha="right")
    plt.yticks([1, 2, 3, 4, 5])
    plx.yticks([1, 2, 3, 4, 5])
    plx.ylim(1, 7)   #space for the legend
    display_graph("How it sounded over time", "Date", "Rating (1-5)", "ratings_over_time.png")


# graph of minutes practised and rating
def graph_minutes_rating(played: pd.DataFrame) -> None:
    plt.figure()
    plt.scatter(played["min_played"], played["sound_quality"])
    plt.yticks([1, 2, 3, 4, 5])
    plx.scatter(played["min_played"], played["sound_quality"], marker="dot")
    plx.yticks([1, 2, 3, 4, 5])
    display_graph("Minutes practised and rating", "Minutes", "Rating (1-5)", "minutes_rating.png")

# graph of how often i gave each rating
def graph_rating_counts(played: pd.DataFrame) -> None:
    counts = played["sound_quality"].value_counts().sort_index()
    plt.figure()
    plt.bar(counts.index, counts.values)
    plx.bar(counts.index.astype(int), counts)
    display_graph("How often I gave each rating", "Rating (1-5)", "Sessions", "rating_counts.png")

# graph of rating of full song and parts
def graph_full_song(played: pd.DataFrame) -> None:
    played.boxplot(column="sound_quality", by="full_prac")
    plt.suptitle("")
    plt.yticks([1, 2, 3, 4, 5])
    full = played[played["full_prac"] == "Yes"]["sound_quality"]
    parts = played[played["full_prac"] == "No"]["sound_quality"]
    plx.box(["No", "Yes"], [parts, full], colors=["blue", "blue"], width=0.3)
    plx.yticks([1, 2, 3, 4, 5])
    display_graph("Rating of full song and parts", "Played the full song", "Rating (1-5)", "full_song.png")


#-------------------------------------------------------------INPUT CHECKS

# asks until text is typed, no commas, for search and new rows
def ask_text(question: str) -> str:
    while True:
        text = input(question).strip()
        if text == "":
            print(RED + "Please type something" + END)
        elif "," in text:
            print(RED + "Please don't use commas" + END)   #a comma would split the CSV row
        else:
            return text

# asks until a whole number from low to high is typed, for menus and rating
def ask_number(question: str, low: int, high: int) -> int:
    while True:
        try:
            number = int(input(question))
        except ValueError:
            print(RED + "Please type a whole number" + END)
            continue
        if low <= number <= high:
            return number
        print(RED + f"Please type a number from {low} to {high}" + END)


# y works for Yes and n works for No
def ask_choice(question: str, choices: list[str]) -> str:
    while True:
        answer = input(question).strip().lower()
        for choice in choices:
            if answer == choice.lower() or answer == choice[0].lower():
                return choice
        print(RED + "Please choose one of: " + ", ".join(choices) + END)

# Enter means today, dates in the future are not allowed
def ask_date(question: str) -> datetime:
    while True:
        text = input(question).strip()
        if text == "":
            return datetime.now()
        try:
            date = datetime.strptime(text, "%d/%m/%Y")
        except ValueError:
            print(RED + "Please type a date like 25/11/2026" + END)
            continue
        if date <= datetime.now():
            return date
        print(RED + "The date can't be in the future" + END)

# times are written as minutes.seconds so 3.58 is 3 min 58 s
def ask_time(question: str) -> float:
    while True:
        try:
            time = float(input(question))
        except ValueError:
            print(RED + "Please type a number like 25 or 3.58" + END)
            continue
        seconds = round(time % 1 * 100)
        if time <= 0 or time > 600:
            print(RED + "Please type a time from 0 to 600 minutes" + END)
        elif seconds >= 60:
            print(RED + "Seconds must be less than 60, e.g. 3.58" + END)
        else:
            return time


#-------------------------------------------------------------ADD ROW
# asks for a new session and saves it to the CSV and the database
def add_row() -> None:
    global df, played   #so the menu shows the new row straight away
    print("Songs so far:", ", ".join(played["song"].unique()))
    date = ask_date("Date (Enter for today): ")
    instrument = ask_text("Instrument: ")
    minutes = ask_time("Minutes practised (e.g. 25 or 3.58): ")
    song = ask_text("Song: ")
    learned = ask_choice("New song learned (y/n): ", ["Yes", "No"])
    rating = ask_number("How it sounded (1-5): ", 1, 5)
    difficulty = ask_choice("Difficulty (easy/medium/hard): ", ["Easy", "Medium", "Hard"])
    duration = ask_time("Song duration (e.g. 3.58): ")
    full = ask_choice("Played the full song (y/n): ", ["Yes", "No"])

    #same format as the rows I write by hand, :g writes 25.0 as 25
    row = [f"{date.day}/{date.month}/{date.year}", instrument, f"{minutes:g}", song,
           learned, str(rating), difficulty, f"{duration:g}", full]
    print("\n" + ",".join(row))
    if ask_choice("Save it? (y/n): ", ["Yes", "No"]) == "No":
        print("Not saved")
        return

    #the CSV doesn't end with a new line so it goes first
    with open("data/music_data.csv", "a", encoding="utf-8") as f:
        f.write("\n" + ",".join(row))

    #the database gets the cleaned values, like the rows loaded at the start
    cursor.execute("""INSERT INTO practice
        (date, instrument, min_played, song, learned, sound_quality, difficulty, duration, full_prac)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (date.strftime("%Y-%m-%d"), instrument, convert_min(minutes), song, learned,
         rating, difficulty, convert_min(duration), full))
    conn.commit()
    df = pd.read_sql_query("SELECT * FROM practice", conn, parse_dates=["date"])
    played = df.dropna(subset=["min_played"])
    print(BLUE + "Saved" + END)


#-------------------------------------------------------------MENU
# clears the terminal, cls is for windows
def clear() -> None:
    os.system("cls" if os.name == "nt" else "clear")

# title in a blue box
def title(text: str) -> None:
    print(BLUE + "╔" + "═" * 50 + "╗")
    print("║" + f"{text:^50}" + "║")
    print("╚" + "═" * 50 + "╝" + END)

# bold heading for a group of options
def heading(text: str) -> None:
    print("\n" + BOLD + "  " + text + END)

# two options on one line
def options(left: str, right: str = "") -> None:
    print(f"  {left:<27}{right}")


# menu for the graphs
def graphs_menu() -> None:
    while True:
        clear()
        title("GRAPHS")
        options("1. Minutes per song", "2. Minutes per day")
        options("3. Days of the week", "4. Rating over time")
        options("5. Minutes and rating", "6. How often each rating")
        options("7. Full song or parts", "8. Back")
        i = ask_number("\nChoose: ", 1, 8)
        match i:
            case 1:
                graph_songs(played)
            case 2:
                graph_days(played)
            case 3:
                graph_weekdays(played)
            case 4:
                graph_ratings_over_time(played)
            case 5:
                graph_minutes_rating(played)
            case 6:
                graph_rating_counts(played)
            case 7:
                graph_full_song(played)
            case 8:
                return


# main menu
def menu() -> None:
    while True:
        clear()
        title("MUSIC PRACTICE")
        heading("SESSIONS")
        options("1. Print all", "2. Search by song")
        options("3. Longest sessions", "4. Days without practice")
        heading("SONGS")
        options("5. Practice per song", "6. Progress of every song")
        options("7. Full song or parts", "8. Learned or not")
        heading("STATISTICS")
        options("9. Summary", "10. Days of the week")
        options("11. Minutes and rating", "12. Graphs")
        print()
        options("13. Add today's row", "0. Quit")
        i = ask_number("\nChoose: ", 0, 13)
        print()
        match i:
            case 1:
                print(df.to_string(index=False))
            case 2:
                search_song(conn)
            case 3:
                top_sessions(conn)
            case 4:
                rest_days(conn)
            case 5:
                practice_per_song(conn)
            case 6:
                song_progress(played)
            case 7:
                full_song_or_parts(conn)
            case 8:
                learned_or_not(played)
            case 9:
                summary(played)
                longest_session(played)
            case 10:
                by_weekday(played)
            case 11:
                correlation(played)
            case 12:
                graphs_menu()
                continue   #no need to press enter after graphs
            case 13:
                add_row()
            case 0:
                conn.close()
                quit()
        input("\nPress Enter to continue")


menu()
