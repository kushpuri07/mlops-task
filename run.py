import argparse
from io import StringIO
import json
import logging
import time
import sys
import pandas as pd
import numpy as np
import yaml
from pathlib import Path


def setup_logging(log_file):
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler(sys.stdout)
        ]
    )


def load_config(config_path):
    logging.info(f"Loading config from {config_path}")
    try:
        with open(config_path, "r") as f:
            config = yaml.safe_load(f)
    except FileNotFoundError:
        raise FileNotFoundError(f"Config file not found: {config_path}")
    except yaml.YAMLError as e:
        raise ValueError(f"Invalid YAML config: {e}")

    required_fields = ["seed", "window", "version"]
    for field in required_fields:
        if field not in config:
            raise ValueError(f"Missing required config field: {field}")

    logging.info(f"Config loaded — seed={config['seed']}, window={config['window']}, version={config['version']}")
    return config


def load_dataset(input_path):
    logging.info(f"Loading dataset from {input_path}")

    if not Path(input_path).exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    try:
        from io import StringIO
        with open(input_path, 'r') as f:
            content = f.read().replace('"', '')
        df = pd.read_csv(StringIO(content))

    except Exception as e:
        raise ValueError(f"Invalid CSV format: {e}")

    if df.empty:
        raise ValueError("Input file is empty")

    if "close" not in df.columns:
        raise ValueError("Missing required column: close")

    logging.info(f"Dataset loaded — {len(df)} rows, columns: {list(df.columns)}")
    return df


def compute_rolling_mean(df, window):
    logging.info(f"Computing rolling mean with window={window}")
    df["rolling_mean"] = df["close"].rolling(window=window).mean()
    logging.info(f"Rolling mean computed — first {window - 1} rows will have NaN values and are excluded from signal")
    return df


def generate_signal(df):
    logging.info("Generating binary signals")
    df["signal"] = np.where(df["close"] > df["rolling_mean"], 1, 0)
    logging.info("Signal generation complete")
    return df


def compute_metrics(df, config, latency_ms):
    valid_df = df.dropna(subset=["rolling_mean"])
    rows_processed = len(valid_df)
    signal_rate = round(float(valid_df["signal"].mean()), 4)

    metrics = {
        "version": config["version"],
        "rows_processed": rows_processed,
        "metric": "signal_rate",
        "value": signal_rate,
        "latency_ms": round(latency_ms, 2),
        "seed": config["seed"],
        "status": "success"
    }

    logging.info(f"Metrics computed — rows_processed={rows_processed}, signal_rate={signal_rate}, latency_ms={latency_ms}")
    return metrics


def write_metrics(metrics, output_path):
    with open(output_path, "w") as f:
        json.dump(metrics, f, indent=2)
    logging.info(f"Metrics written to {output_path}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--config", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--log-file", required=True)
    args = parser.parse_args()

    setup_logging(args.log_file)
    logging.info("Job started")

    start_time = time.time()

    try:
        config = load_config(args.config)
        np.random.seed(config["seed"])

        df = load_dataset(args.input)
        df = compute_rolling_mean(df, config["window"])
        df = generate_signal(df)

        latency_ms = (time.time() - start_time) * 1000
        metrics = compute_metrics(df, config, latency_ms)

        write_metrics(metrics, args.output)
        logging.info("Job completed successfully")
        print(json.dumps(metrics, indent=2))
        sys.exit(0)

    except Exception as e:
        latency_ms = (time.time() - start_time) * 1000
        error_metrics = {
            "version": "v1",
            "status": "error",
            "error_message": str(e)
        }
        try:
            write_metrics(error_metrics, args.output)
        except Exception:
            pass
        logging.error(f"Job failed: {e}")
        print(json.dumps(error_metrics, indent=2))
        sys.exit(1)


if __name__ == "__main__":
    main()