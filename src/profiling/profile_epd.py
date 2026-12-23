from pathlib import Path
import pandas as pd



DATA_DIR = Path("data/raw")

csv_files = list(DATA_DIR.glob("*.csv"))

if len(csv_files) !=1:
    raise ValueError(f"Aucun fichier csf n'est présent, {len(csv_files)}")

csv_path = csv_files[0]

df = pd.read_csv(csv_path, low_memory=False)

print("Dimensions :", df.shape)

print("\nColonnes :")
print(df.columns.tolist())

print("\nAperçu :")
print(df.head())

print("\nTypes :")
print(df.dtypes)

# Missing data
missing = pd.DataFrame(
    {"column": df.columns,
    "null_count": df.isna().sum().values,
    "null_pct": (df.isna().mean().values * 100).round(2) 
    }
)

missing = missing.sort_values("null_pct", ascending=False)
print(missing.to_string(index=False))

# Unicity data
print("Nombre de lignes :", len(df))
print("Doublons exacts :", df.duplicated().sum())
print("Nombre de colonnes :", len(df.columns))

# Statistics per column
profile = pd.DataFrame(
    {
        "column": df.columns,
        "dtype": df.dtypes.astype(str).values,
        "null_count": df.isna().sum().values,
        "null_pct": (df.isna().mean().values * 100).round(2),
        "distinct_count": df.nunique(dropna=True).values
    }
)

profile["distinct_pct"] = (
    profile["distinct_count"] /max(len(df),1) * 100
).round(2)

print(profile.to_string(index=False))

# Save in a csv file
output_dir = Path("reports")
output_dir.mkdir(exist_ok=True)

profile.to_csv(output_dir/ "data_profile.csv", index=False)