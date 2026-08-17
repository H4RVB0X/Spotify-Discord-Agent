from abc import ABC, abstractmethod

class PlayStorage(ABC):

    @abstractmethod
    def save_play(self, track_id: str, track: str, artist: str, played_at: str, duration_ms: int):
        pass

    @abstractmethod
    def get_plays(self, start: str, end: str):
        pass

    @abstractmethod
    def search_plays(self, track_name: str = None, artist_name: str = None):
        pass