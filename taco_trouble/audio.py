from taco_trouble.assets import AssetStore


class AudioService:
    def __init__(self, assets: AssetStore) -> None:
        self._assets = assets

    def play(self, filename: str) -> None:
        sound = self._assets.sound(filename)
        if sound is not None:
            sound.play()

    def play_ambient(self, filename: str) -> None:
        sound = self._assets.sound(filename)
        if sound is not None and not sound.get_num_channels():
            sound.play(loops=-1)
