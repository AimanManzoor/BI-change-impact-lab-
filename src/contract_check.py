import argparse
import sqlite3
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

EXPECTED = {
    "order_summary": {
        "columns": ["customer_id", "total_amount"],
        "rows": [(1, 150), (2, 200)]
    },
    "regional_sales": {
        "columns": ["region", "total_amount"],
        "rows": [("North", 150), ("South", 200)]
    },
    "customer_directory": {
        "columns": ["customer_id", "region"],
        "rows": [(1, "North"), (2, "South")]
    }
}


def validate(scenario="baseline"):

    sql = (
        ROOT / "examples" / "retail.sql"
    ).read_text()

    # Controlled synthetic change scenarios
    if scenario == "rename":

        sql = sql.replace(
            "AS total_amount",
            "AS revenue",
            1
        )

    elif scenario == "calculation":

        sql = sql.replace(
            "SUM(amount)",
            "SUM(amount) * 0.9",
            1
        )

    elif scenario != "baseline":

        raise ValueError("Unsupported scenario")

    results = []

    with sqlite3.connect(":memory:") as con:

        con.executescript(sql)

        con.executemany(
            "INSERT INTO customers VALUES (?, ?)",
            [
                (1, "North"),
                (2, "South")
            ]
        )

        con.executemany(
            "INSERT INTO orders VALUES (?, ?, ?)",
            [
                (101, 1, 100),
                (102, 1, 50),
                (103, 2, 200)
            ]
        )

        for view, expected in EXPECTED.items():

            try:

                cursor = con.execute(
                    f'SELECT * FROM "{view}" ORDER BY 1'
                )

                columns = [
                    col[0]
                    for col in cursor.description
                ]

                rows = cursor.fetchall()

                schema_pass = (
                    columns == expected["columns"]
                )

                calculation_pass = (
                    rows == expected["rows"]
                )

                results.append({
                    "view": view,
                    "schema_pass": schema_pass,
                    "calculation_pass": calculation_pass,
                    "status": (
                        "PASS"
                        if schema_pass and calculation_pass
                        else "FAIL"
                    )
                })

            except sqlite3.Error as error:

                results.append({
                    "view": view,
                    "status": "FAIL",
                    "error": str(error)
                })

    return results


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--scenario",
        choices=["baseline", "rename", "calculation"],
        default="baseline"
    )

    args = parser.parse_args()

    results = validate(args.scenario)

    print(json.dumps(results, indent=2))

    raise SystemExit(
        0 if all(
            r["status"] == "PASS"
            for r in results
        ) else 1
    )
