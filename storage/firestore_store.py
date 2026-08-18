from google.cloud import firestore
from storage.base import PlayStorage
from google.cloud.firestore_v1.base_query import FieldFilter

class FirestoreStore(PlayStorage):
    def __init__(self, collection_name="plays"):
        self.db = firestore.Client()
        self.collection = self.db.collection(collection_name)

    def save_play(self, track_id, track, artist, played_at, duration_ms):
        doc_id = f"{track_id}_{played_at}" 
        doc_ref = self.collection.document(doc_id)
        if doc_ref.get().exists:
            return
        doc_ref.set({
            "track_id": track_id,
            "track": track,
            "artist": artist,
            "played_at": played_at,
            "duration_ms": duration_ms
        })

    def get_plays(self, start, end):
        query = self.collection.where(filter=FieldFilter("played_at", ">=", start)).where(filter=FieldFilter("played_at", "<=", end))
        docs = query.stream()
        return [
            (d.get("track_id"), d.get("track"), d.get("artist"), d.get("played_at"), d.get("duration_ms"))
            for d in docs
        ]

    def search_plays(self, track_name=None, artist_name=None):
        query = self.collection
        if track_name:
            query = query.where(filter=FieldFilter("track", "==", track_name))
        if artist_name:
            query = query.where(filter=FieldFilter("artist", "==", artist_name))
        if not track_name and not artist_name:
            return []
        docs = query.stream()
        return [
            (d.get("track_id"), d.get("track"), d.get("artist"), d.get("played_at"), d.get("duration_ms"))
            for d in docs
        ]