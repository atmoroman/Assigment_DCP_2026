import pandas as pd
import matplotlib.pyplot as plt
import plotext as plx
import sqlite3
import os

#colors for the terminal, END changes it back to normal
BLUE = "\033[94m"
RED = "\033[91m"
BOLD = "\033[1m"
END = "\033[0m"

def convert_min(time):
#turn a time written as minutes.seconds into minutes, e.g. 3.58 (3 min 58 s) -> 3.97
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
#days where i didn't practise
def rest_days(conn):
    result = pd.read_sql_query("SELECT date FROM practice WHERE min_played IS NULL", conn)
    print(result.to_string(index=False))

#5 longest sessions
def top_sessions(conn):
    result = pd.read_sql_query("SELECT date, song, min_played FROM practice ORDER BY min_played DESC LIMIT 5", conn)
    print(result.to_string(index=False))

#practise per song
def practice_per_song(conn):
    result = pd.read_sql_query("""SELECT song, COUNT(*) AS sessions,
                                         ROUND(SUM(min_played), 2) AS total,
                                         ROUND(AVG(sound_quality), 2) AS rating
                                    FROM practice
                                    WHERE min_played IS NOT NULL
                                    GROUP BY song
                                    ORDER BY rating DESC""", conn)
    print(result.to_string(index=False))

#played full song or parts
def full_song_or_parts(conn):
    result = pd.read_sql_query("""SELECT full_prac, COUNT(*) AS sessions,
                                         ROUND(AVG(min_played), 2) AS avg_min,
                                         ROUND(AVG(sound_quality), 2) AS rating
                                    FROM practice
                                    WHERE min_played IS NOT NULL
                                    GROUP BY full_prac
                                    ORDER BY rating DESC""", conn)
    print(result.to_string(index=False))

#search by song
def search_song(conn):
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

#summary of all sessions
def summary(played):
    print("Sessions:", len(played))
    print("Days practised:", played["date"].nunique())
    print("Total hours:", round(played["min_played"].sum() / 60, 2))
    print("Average rating:", round(played["sound_quality"].mean(), 2))

#longest session
def longest_session(played):
    longest = played.loc[played["min_played"].idxmax()]
    date = longest["date"].strftime("%Y-%m-%d")
    print("Longest session:", longest["min_played"], "minutes,", longest["song"], "on", date)

#first and last rating of every song
def song_progress(played):
    ratings = played.sort_values("date").groupby("song")["sound_quality"]
    result = pd.DataFrame({"sessions": ratings.count(), "first": ratings.first(), "last": ratings.last()})
    result["change"] = result["last"] - result["first"]
    print(result.sort_values("change", ascending=False))

#songs that are learned and songs that are not
def learned_or_not(played):
    print(played.groupby("learned")[["min_played", "sound_quality"]].mean().round(2))

#minutes for each day of the week
def by_weekday(played):
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    weekday = played["date"].dt.day_name()
    #groupby sorts by alphabet so reindex puts the days in order
    print(played.groupby(weekday)["min_played"].agg(["count", "sum", "mean"]).reindex(days).round(2))

#do longer sessions have better rating
def correlation(played):
    print("Correlation of minutes and rating:", round(played["min_played"].corr(played["sound_quality"]), 2))



#-------------------------------------------------------------GRAPHS

#saves the matplotlib picture and shows the plotext graph in the terminal
def display_graph(title, xlbl, ylbl, file):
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

def graph_songs(played):
    totals = played.groupby("song")["min_played"].sum().sort_values()
    plt.figure()
    plt.barh(totals.index, totals.values)
    plx.bar(totals.index, totals, orientation="horizontal", width=0.5)
    display_graph("Minutes practised per song", "Minutes", "Song", "songs.png")

def graph_days(played):
    totals = played.groupby("date")["min_played"].sum()
    plt.figure(figsize=(10, 5))
    plt.bar(totals.index, totals.values)
    #plotext puts bars next to each other so days without practice are added as 0
    all_days = totals.asfreq("D", fill_value=0)
    plx.bar(all_days.index.strftime("%d/%m"), all_days)
    display_graph("Minutes practised per day", "Date", "Minutes", "days.png")


def graph_weekdays(played):
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    weekday = played["date"].dt.day_name()
    totals = played.groupby(weekday)["min_played"].sum().reindex(days)
    plt.figure()
    plt.bar(totals.index, totals.values)
    plx.bar(totals.index, totals)
    display_graph("Minutes practised by day of the week", "Day", "Minutes", "weekday.png")



def graph_ratings_over_time(played):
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


def graph_minutes_rating(played):
    plt.figure()
    plt.scatter(played["min_played"], played["sound_quality"])
    plt.yticks([1, 2, 3, 4, 5])
    plx.scatter(played["min_played"], played["sound_quality"], marker="dot")
    plx.yticks([1, 2, 3, 4, 5])
    display_graph("Minutes practised and rating", "Minutes", "Rating (1-5)", "minutes_rating.png")

def graph_rating_counts(played):
    counts = played["sound_quality"].value_counts().sort_index()
    plt.figure()
    plt.bar(counts.index, counts.values)
    plx.bar(counts.index.astype(int), counts)
    display_graph("How often I gave each rating", "Rating (1-5)", "Sessions", "rating_counts.png")

def graph_full_song(played):
    played.boxplot(column="sound_quality", by="full_prac")
    plt.suptitle("")
    plt.yticks([1, 2, 3, 4, 5])
    full = played[played["full_prac"] == "Yes"]["sound_quality"]
    parts = played[played["full_prac"] == "No"]["sound_quality"]
    plx.box(["No", "Yes"], [parts, full], colors=["blue", "blue"], width=0.3)
    plx.yticks([1, 2, 3, 4, 5])
    display_graph("Rating of full song and parts", "Played the full song", "Rating (1-5)", "full_song.png")


#-------------------------------------------------------------INPUT CHECKS

#for search
def ask_text(question):
    while True:
        text = input(question).strip()
        if text != "":
            return text
        print(RED + "Please type something" + END)

#for menu
def ask_number(question, low, high):
    while True:
        try:
            number = int(input(question))
        except ValueError:
            print(RED + "Please type a whole number" + END)
            continue
        if low <= number <= high:
            return number
        print(RED + f"Please type a number from {low} to {high}" + END)


#-------------------------------------------------------------MENU
def clear():
    os.system("cls" if os.name == "nt" else "clear")

def title(text):
    print(BLUE + "╔" + "═" * 50 + "╗")
    print("║" + f"{text:^50}" + "║")
    print("╚" + "═" * 50 + "╝" + END)

def heading(text):
    print("\n" + BOLD + "  " + text + END)

#two options on one line
def options(left, right=""):
    print(f"  {left:<27}{right}")


def graphs_menu():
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


def menu():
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
        options("13. Quit")
        i = ask_number("\nChoose: ", 1, 13)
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
                conn.close()
                quit()
        input("\nPress Enter to continue")


menu()
