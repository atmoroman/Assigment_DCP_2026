import pandas as pd
import sqlite3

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

#-------------------------------------------------------------SQL QUERIS
