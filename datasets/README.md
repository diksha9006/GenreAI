# Datasets

Nothing in this project downloads data automatically. You download and extract datasets yourself, then point the
training scripts at them. Dataset folders are ignored by Git (see `.gitignore`).

> I could not browse the internet while writing this project, so please check each source yourself for the current
> download link and license terms before using it.

## Music: GTZAN (10 genres)

GTZAN contains 1,000 audio clips of 30 seconds (100 per genre): blues, classical, country, disco, hiphop, jazz,
metal, pop, reggae, rock. A common place to get it is Kaggle - search for **"GTZAN Dataset - Music Genre
Classification"**. (A Kaggle account is free; the download is roughly 1 GB.)

Extract it so the genre folders sit inside `datasets/gtzan/`. Either of these layouts works:

```
GenreAI/datasets/gtzan/genres_original/blues/blues.00000.wav
GenreAI/datasets/gtzan/Data/genres_original/blues/blues.00000.wav     (Kaggle's layout)
```

Other folders in the Kaggle archive (`images_original`, the `.csv` feature files) are not used.

Check it without training:

```powershell
cd backend
python -m scripts.train_music_model --dataset-dir ..\datasets\gtzan --check-only
```

Known GTZAN issues (documented honestly in the evaluation report): one file (`jazz.00054.wav`) is commonly
reported as damaged and is skipped automatically; the set has repeated artists and some duplicate tracks, so test
accuracy can be optimistic; and it covers only 10 Western genres, so the model cannot recognise other genres.

## Video: you assemble a labelled folder

There is no single standard small "video genre" dataset bundled with this project. Create:

```
GenreAI/datasets/video/<category_name>/<video files: .mp4 .mov .avi .webm .mkv>
```

Use at least 2 categories and at least 10 videos per category (30+ per category is strongly recommended).
Options: collect your own clips (make sure you have the right to use them), or use a public action-recognition
dataset such as UCF101 and keep a few classes. Note that UCF101 labels *actions* (e.g. "Archery"), not film genres -
the app will simply report whichever categories you trained it on.

```powershell
cd backend
python -m scripts.train_video_model --dataset-dir ..\datasets\video --check-only
```
