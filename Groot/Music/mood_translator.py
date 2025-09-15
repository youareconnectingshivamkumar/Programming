import os
import spotipy
from spotipy.oauth2 import SpotifyClientCredentials
from textblob import TextBlob

# --- 1. SETUP SPOTIFY API ---
# IMPORTANT: Set your Spotify API credentials as environment variables
# or replace the strings below with your actual credentials.
# To set environment variables:
# On macOS/Linux: export SPOTIFY_CLIENT_ID='your_id'
# On Windows: set SPOTIFY_CLIENT_ID=your_id
client_id = os.getenv("SPOTIFY_CLIENT_ID", "d996e7190b434e0bb73820449943bf50")
client_secret = os.getenv("SPOTIFY_CLIENT_SECRET", "566542f569514b02b45f6c2d96c8c506")

# Authenticate with Spotify
try:
    client_credentials_manager = SpotifyClientCredentials(client_id=client_id, client_secret=client_secret)
    sp = spotipy.Spotify(client_credentials_manager=client_credentials_manager)
    print("✅ Spotify Authentication Successful")
except Exception as e:
    print(f"❌ Error authenticating with Spotify: {e}")
    print("Please ensure your SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET are set correctly.")
    exit()


def analyze_mood(text: str) -> tuple[float, float]:
    """
    Analyzes the mood of a text using TextBlob.
    Returns a tuple of (valence, arousal).
    - Polarity -> Valence (Positivity of the mood)
    - Subjectivity -> Arousal (Intensity of the mood)
    """
    blob = TextBlob(text)
    # Polarity is between -1 (negative) and 1 (positive)
    # We'll normalize it to 0-1 for valence
    valence = (blob.sentiment.polarity + 1) / 2
    # Subjectivity is between 0 (objective) and 1 (subjective/intense)
    arousal = blob.sentiment.subjectivity

    print(f"🧠 Mood Analysis: Valence={valence:.2f}, Arousal={arousal:.2f}")
    return valence, arousal

def map_mood_to_music_features(valence: float, arousal: float) -> dict:
    """
    Maps valence and arousal to a dictionary of target audio features for Spotify.
    This is our simple, rule-based "Translator".
    """
    features = {
        'seed_genres': ['pop', 'electronic', 'chill'], # Base genres
        'limit': 20
    }

    # High Energy, Happy Mood 😃
    if valence > 0.65 and arousal > 0.5:
        print("🎶 Mood Category: Energetic & Happy")
        features.update({
            'target_valence': valence,
            'target_energy': arousal,
            'target_danceability': 0.7 + (arousal - 0.5), # Boost danceability
            'min_tempo': 115
        })
    # Sad, Reflective Mood 😢
    elif valence < 0.35 and arousal > 0.4:
        print("🎶 Mood Category: Sad & Intense / Reflective")
        features.update({
            'target_valence': valence,
            'target_energy': arousal * 0.8, # Slightly less energy than raw arousal
            'target_mode': 0, # Minor key
            'max_tempo': 110,
            'seed_genres': ['acoustic', 'sad', 'ambient']
        })
    # Calm, Relaxed Mood 😌
    elif arousal < 0.4:
        print("🎶 Mood Category: Calm & Relaxed")
        features.update({
            'target_valence': max(0.4, valence), # Avoid being too sad
            'target_energy': arousal,
            'target_acousticness': 0.8, # High acousticness for calm tracks
            'max_tempo': 100
        })
    # Angry, Intense Mood 😠
    elif valence < 0.4 and arousal > 0.6:
        print("🎶 Mood Category: Angry & Intense")
        features.update({
            'target_energy': arousal,
            'target_valence': valence,
            'target_mode': 0, # Minor key
            'min_tempo': 125,
            'seed_genres': ['metal', 'industrial', 'rock']
        })
    # Default case (Neutral)
    else:
        print("🎶 Mood Category: Neutral")
        features.update({
            'target_valence': valence,
            'target_energy': arousal
        })

    return features

def get_playlist_recommendations(features: dict):
    """
    Gets track recommendations from Spotify based on the audio features.
    """
    try:
        # **Clean up features**: remove None values before making API call
        cleaned_features = {k: v for k, v in features.items() if v is not None}
        
        results = sp.recommendations(**cleaned_features)
        
        if not results['tracks']:
            print("\n❌ Couldn't find any tracks matching that mood. Try being more specific!")
            return

        print("\n🎧 Here's a playlist for your mood:")
        print("-" * 40)
        for i, track in enumerate(results['tracks']):
            artist = track['artists'][0]['name']
            name = track['name']
            print(f"{i+1}. {name} by {artist}")
        print("-" * 40)

    except Exception as e:
        print(f"\n❌ An error occurred while fetching recommendations: {e}")


def main():
    """Main function to run the mood translator."""
    print("--- AI Mood to Music Translator ---")
    print("Tell me how you're feeling today, and I'll make a playlist for you.")

    while True:
        user_input = input("\n> How are you feeling? (or type 'quit' to exit)\n> ")
        if user_input.lower() == 'quit':
            break
        if not user_input:
            continue

        # 1. Analyze the text to get mood metrics
        valence, arousal = analyze_mood(user_input)

        # 2. Map mood to music features
        music_features = map_mood_to_music_features(valence, arousal)

        # 3. Get and display the playlist
        get_playlist_recommendations(music_features)

if __name__ == "__main__":
    main()