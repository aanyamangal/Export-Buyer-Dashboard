
from flask import Flask, render_template, request, redirect, send_file
import pandas as pd
import os
import re

app = Flask(__name__)

FILE = "buyers.csv"

COLUMNS = [
    "Company",
    "Contact Person",
    "Buyer Type",
    "Country",
    "City",
    "Email",
    "Email Status"
]


def load_buyers():
    if os.path.exists(FILE):
        return pd.read_csv(FILE)
    return pd.DataFrame(columns=COLUMNS)


def save_buyers(df):
    df.to_csv(FILE, index=False)


def validate_email(email):
    pattern = r"^[\w\.-]+@[\w\.-]+\.\w+$"
    return bool(re.match(pattern, email))


@app.route("/")
def dashboard():
    df = load_buyers()

    total = len(df)
    valid = len(df[df["Email Status"] == "Valid"]) if total else 0
    companies = df["Company"].nunique() if total else 0
    countries = df["Country"].nunique() if total else 0
    category_counts = (
    df["Buyer Type"].value_counts().to_dict()
    if total else {}
)
    return render_template(
        "index.html",
        buyers=df.to_dict(orient="records"),
        total=total,
        valid=valid,
        companies=companies,
        countries=countries,
        category_counts=category_counts
    )


@app.route("/add", methods=["POST"])
def add_buyer():
    df = load_buyers()

    company = request.form["company"].strip()
    contact = request.form["contact"].strip()
    buyer_type = request.form["buyer_type"]
    country = request.form["country"].strip()
    city = request.form["city"].strip()
    email = request.form["email"].strip().lower()

    if email in df["Email"].astype(str).str.lower().values:
        return "This email already exists. Please go back and try another."

    status = "Valid" if validate_email(email) else "Invalid"

    new_buyer = pd.DataFrame([{
        "Company": company,
        "Contact Person": contact,
        "Buyer Type": buyer_type,
        "Country": country,
        "City": city,
        "Email": email,
        "Email Status": status
    }])

    df = pd.concat([df, new_buyer], ignore_index=True)
    save_buyers(df)

    return redirect("/")

@app.route("/delete/<email>")
def delete_buyer(email):
    df = load_buyers()

    df = df[df["Email"].str.lower() != email.lower()]

    save_buyers(df)

    return redirect("/")

@app.route("/edit/<email>", methods=["GET", "POST"])
def edit_buyer(email):
    df = load_buyers()

    buyer = df[df["Email"].str.lower() == email.lower()]

    if buyer.empty:
        return redirect("/")

    if request.method == "POST":
        index = buyer.index[0]

        df.loc[index, "Company"] = request.form["company"]
        df.loc[index, "Contact Person"] = request.form["contact"]
        df.loc[index, "Buyer Type"] = request.form["buyer_type"]
        df.loc[index, "Country"] = request.form["country"]
        df.loc[index, "City"] = request.form["city"]
        df.loc[index, "Email"] = request.form["email"].strip().lower()
        df.loc[index, "Email Status"] = (
            "Valid" if validate_email(request.form["email"]) else "Invalid"
        )

        save_buyers(df)
        return redirect("/")

    return render_template(
        "edit.html",
        buyer=buyer.iloc[0].to_dict()
    )

@app.route("/download")
def download_csv():
    if not os.path.exists(FILE):
        return "No buyer records available."

    return send_file(
        FILE,
        as_attachment=True,
        download_name="export_buyers.csv"
    )

@app.route("/marketing")
def marketing():
    return render_template("marketing.html")

@app.route("/import", methods=["GET", "POST"])
def import_csv():
    message = ""

    if request.method == "POST":
        file = request.files.get("file")

        if not file or file.filename == "":
            message = "Please select a CSV file."

        else:
            try:
                new_df = pd.read_csv(file)

                required_columns = [
                    "Company",
                    "Contact Person",
                    "Buyer Type",
                    "Country",
                    "City",
                    "Email"
                ]

                if not all(col in new_df.columns for col in required_columns):
                    message = "CSV file has incorrect column names."

                else:
                    df = load_buyers()

                    new_df["Email"] = new_df["Email"].astype(str).str.strip().str.lower()
                    new_df["Email Status"] = new_df["Email"].apply(
                        lambda email: "Valid" if validate_email(email) else "Invalid"
                    )

                    df["Email"] = df["Email"].astype(str).str.strip().str.lower()

                    combined = pd.concat([df, new_df], ignore_index=True)
                    combined = combined.drop_duplicates(
                        subset=["Email"], keep="first"
                    )

                    save_buyers(combined)
                    message = "CSV imported successfully!"

            except Exception:
                message = "Unable to read this file. Please upload a valid CSV."

    return render_template("import.html", message=message)


if __name__ == "__main__":
    app.run(debug=True)
