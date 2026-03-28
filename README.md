# MLOps Task - Batch Signal Pipeline

A minimal MLOps-style batch job that computes a rolling mean on OHLCV data and generates binary trading signals.

## Local Run

Install dependencies:
pip install -r requirements.txt

Run the pipeline:
python run.py --input data.csv --config config.yaml --output metrics.json --log-file run.log

## Docker Build and Run

Build the image:
docker build -t mlops-task .

Run the container:
docker run --rm mlops-task

## Example metrics.json

{
  "version": "v1",
  "rows_processed": 9996,
  "metric": "signal_rate",
  "value": 0.4991,
  "latency_ms": 12.58,
  "seed": 42,
  "status": "success"
}