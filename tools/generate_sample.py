from pathlib import Path

from PIL import Image, ImageDraw


def main() -> None:
    output = Path(__file__).resolve().parents[1] / "samples" / "sample_artwork.png"
    output.parent.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGBA", (720, 480), "white")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((70, 70, 650, 410), radius=55, fill="#f2c14e")
    draw.ellipse((135, 120, 335, 320), fill="#202020")
    draw.polygon([(405, 330), (520, 125), (625, 330)], fill="#2878d0")
    draw.line((115, 365, 605, 365), fill="#202020", width=16)
    draw.arc((250, 155, 470, 350), start=205, end=335, fill="white", width=20)
    image.save(output)
    print(output)


if __name__ == "__main__":
    main()
