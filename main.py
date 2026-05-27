import argparse
import subprocess
import json
from pathlib import Path


def run_command(command):
    result = subprocess.run(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr)
    return result.stdout


def get_duration(video_path):
    command = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "json",
        str(video_path)
    ]
    output = run_command(command)
    data = json.loads(output)
    return float(data["format"]["duration"])


def build_atempo_filter(speed):
    tempo = speed
    filters = []

    while tempo > 2.0:
        filters.append("atempo=2.0")
        tempo /= 2.0

    while tempo < 0.5:
        filters.append("atempo=0.5")
        tempo /= 0.5

    filters.append(f"atempo={tempo:.6f}")
    return ",".join(filters)


def make_output_path(output_name, output_dir=None):
    output_path = Path(output_name)

    if output_dir is not None:
        output_folder = Path(output_dir)
        output_folder.mkdir(parents=True, exist_ok=True)
        output_path = output_folder / output_path.name

    if output_path.suffix == "":
        output_path = output_path.with_suffix(".mp4")

    return output_path


def adjust_video_duration(input_path, output_name, target_duration, output_dir=None):
    input_path = Path(input_path)
    output_path = make_output_path(output_name, output_dir)

    if not input_path.exists():
        raise FileNotFoundError(f"入力動画が見つかりません: {input_path}")

    original_duration = get_duration(input_path)
    speed = original_duration / target_duration

    video_filter = f"setpts={1 / speed:.8f}*PTS"
    audio_filter = build_atempo_filter(speed)

    command = [
        "ffmpeg",
        "-y",
        "-i", str(input_path),
        "-filter_complex", f"[0:v]{video_filter}[v];[0:a]{audio_filter}[a]",
        "-map", "[v]",
        "-map", "[a]",
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "23",
        "-c:a", "aac",
        "-b:a", "192k",
        str(output_path)
    ]

    run_command(command)

    print(f"元の長さ: {original_duration:.2f}秒")
    print(f"目標の長さ: {target_duration:.2f}秒")
    print(f"再生速度: {speed:.3f}倍")
    print(f"出力完了: {output_path}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", help="入力動画ファイル")
    parser.add_argument("output", help="出力動画ファイル名")
    parser.add_argument("target", type=float, help="目標の動画時間 秒")
    parser.add_argument("-d", "--dir", help="出力先フォルダー")
    args = parser.parse_args()

    if args.target <= 0:
        raise ValueError("目標時間は0より大きい数にしてください")

    adjust_video_duration(args.input, args.output, args.target, args.dir)


if __name__ == "__main__":
    main()
