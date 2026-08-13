from datetime import datetime
from extract import extract_all
from transform import transform
from load import load, start_etl_run

def run_pipeline():
    started_at = datetime.now()
    print("\n" + "="*50)
    print(f"  PIPELINE STARTED: {started_at.strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*50)

    run_id = start_etl_run()
    print(f"  Run ID: #{run_id}")

    rows_extracted = rows_transformed = 0
    try:
        raw_data         = extract_all()
        rows_extracted   = len(raw_data["visits"])
        transformed      = transform(raw_data)
        rows_transformed = len(transformed)
        rows_loaded = load(
            records=transformed, run_id=run_id,
            rows_extracted=rows_extracted,
            rows_transformed=rows_transformed
        )
        finished_at = datetime.now()
        duration    = (finished_at - started_at).seconds
        print("\n" + "="*50)
        print(f"  PIPELINE COMPLETED SUCCESSFULLY")
        print(f"  Run ID:      #{run_id}")
        print(f"  Extracted:   {rows_extracted} visit rows")
        print(f"  Transformed: {rows_transformed} patient records")
        print(f"  Loaded:      {rows_loaded} records upserted")
        print(f"  Duration:    {duration}s")
        print(f"  Finished:    {finished_at.strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*50 + "\n")
        return True
    except Exception as e:
        print(f"\n  PIPELINE FAILED: {e}\n")
        return False

if __name__ == "__main__":
    run_pipeline()
