# captions_srt.py — Convert word timestamps → SRT subtitle file

def save_srt(words, out_path):
    """
    Convert word-level timestamps into readable SRT captions.
    Groups into ~1.5s blocks automatically.
    """

    def fmt(t):
        hrs = int(t // 3600)
        mins = int((t % 3600) // 60)
        secs = int(t % 60)
        ms = int((t * 1000) % 1000)
        return f"{hrs:02}:{mins:02}:{secs:02},{ms:03}"

    srt_lines = []
    idx = 1

    block_words = []
    start_t = None
    end_t = None

    for w in words:
        if start_t is None:
            start_t = w["start"]

        block_words.append(w["word"])
        end_t = w["end"]

        # break block every 1.5 seconds or punctuation
        if (end_t - start_t >= 1.5) or w["word"].endswith((".", "?", "!")):
            srt_lines.append(
                f"{idx}\n{fmt(start_t)} --> {fmt(end_t)}\n{' '.join(block_words)}\n\n"
            )
            idx += 1
            block_words = []
            start_t = None

    # leftover
    if block_words:
        srt_lines.append(
            f"{idx}\n{fmt(start_t)} --> {fmt(end_t)}\n{' '.join(block_words)}\n\n"
        )

    with open(out_path, "w") as f:
        f.writelines(srt_lines)

    return out_path
