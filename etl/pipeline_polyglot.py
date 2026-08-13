# ================================================
# PIPELINE — polyglot ETL orchestrator
# MariaDB + MongoDB → PostgreSQL
# ================================================

from datetime import datetime
from extract import extract_all
from transform import transform, transform_dept_summary
from load import load, start_etl_run

def run_pipeline():
    started_at = datetime.now()
    print("\n" + "="*55)
    print(f"  POLYGLOT PIPELINE STARTED")
    print(f"  Sources:  MariaDB + MongoDB")
    print(f"  Target:   PostgreSQL")
    print(f"  Started:  {started_at.strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*55)

    run_id = start_etl_run()
    print(f"  Run ID: #{run_id}")

    rows_extracted = rows_transformed = 0
    try:
        # extract from both sources
        raw_data       = extract_all()
        rows_extracted = len(raw_data["visits"]) + \
                         len(raw_data["clinical_notes"])

        # transform
        analytics      = transform(raw_data)
        dept_summaries = transform_dept_summary(raw_data["visits"])
        rows_transformed = len(analytics) + len(dept_summaries)

        # load to PostgreSQL
        rows_loaded = load(
            records        = analytics,
            dept_summaries = dept_summaries,
            run_id         = run_id,
            rows_extracted = rows_extracted,
            rows_transformed = rows_transformed
        )

        finished_at = datetime.now()
        duration    = (finished_at - started_at).seconds

        print("\n" + "="*55)
        print(f"  PIPELINE COMPLETED SUCCESSFULLY")
        print(f"  Run ID:        #{run_id}")
        print(f"  Extracted:     {rows_extracted} records")
        print(f"  Transformed:   {rows_transformed} records")
        print(f"  Loaded:        {rows_loaded} records to PostgreSQL")
        print(f"  Duration:      {duration}s")
        print(f"  Finished:      {finished_at.strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*55 + "\n")
        return True

    except Exception as e:
        print(f"\n  PIPELINE FAILED: {e}\n")
        return False

if __name__ == "__main__":
    run_pipeline()
