import pandas as pd
import numpy as np
import torch
from transformers import DistilBertTokenizerFast, DistilBertForSequenceClassification
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.cluster import DBSCAN
import folium
from geopy.distance import geodesic
import re
from datetime import datetime, timedelta
import json
import pickle
from typing import List, Dict, Tuple, Optional
import warnings
warnings.filterwarnings('ignore')

class TweetTrafficAnalyzer:
    """
    Tweet Traffic Analyzer for Disaster Detection
    
    This model analyzes disaster tweets and provides confidence levels based on:
    1. Tweet similarity (semantic analysis)
    2. Location clustering (geographic proximity)
    3. Temporal patterns (time-based analysis)
    4. Volume analysis (number of similar tweets)
    """
    
    def __init__(self, model_path: str = "./distilbert-disaster"):
        """
        Initialize the Tweet Traffic Analyzer
        
        Args:
            model_path: Path to the pre-trained DistilBERT model
        """
        self.model_path = model_path
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        
        # Load models
        self.tokenizer = None
        self.model = None
        self.tfidf_vectorizer = None
        
        # Data storage
        self.tweet_database = []
        self.location_clusters = []
        self.similarity_cache = {}
        
        # Configuration
        self.similarity_threshold = 0.7
        self.location_radius_km = 50.0
        self.min_cluster_size = 2
        self.time_window_hours = 24
        
        # Load models
        self._load_models()
        
    def _load_models(self):
        """Load the DistilBERT model and TF-IDF vectorizer"""
        try:
            # Load DistilBERT
            self.tokenizer = DistilBertTokenizerFast.from_pretrained(self.model_path)
            self.model = DistilBertForSequenceClassification.from_pretrained(self.model_path)
            self.model.to(self.device)
            self.model.eval()
            
            # Initialize TF-IDF vectorizer
            self.tfidf_vectorizer = TfidfVectorizer(
                max_features=1000,
                stop_words='english',
                ngram_range=(1, 2),
                min_df=1  # Changed from 2 to 1 to avoid pruning issues
            )
            
            print("✅ Models loaded successfully")
            
        except Exception as e:
            print(f"❌ Error loading models: {e}")
            raise
    
    def predict_disaster(self, text: str) -> Tuple[int, float]:
        """
        Predict if a tweet indicates a disaster
        
        Args:
            text: Tweet text
            
        Returns:
            Tuple of (prediction, confidence)
        """
        try:
            inputs = self.tokenizer(
                text, 
                truncation=True, 
                padding=True, 
                max_length=128, 
                return_tensors="pt"
            )
            inputs = {k: v.to(self.device) for k, v in inputs.items()}
            
            with torch.no_grad():
                outputs = self.model(**inputs)
                probabilities = torch.softmax(outputs.logits, dim=-1)
                prediction = torch.argmax(outputs.logits, dim=-1).item()
                confidence = probabilities[0][prediction].item()
            
            return prediction, confidence
            
        except Exception as e:
            print(f"Error in disaster prediction: {e}")
            return 0, 0.0
    
    def extract_location(self, text: str) -> Optional[Tuple[float, float, str]]:
        """
        Extract location from tweet text using simple pattern matching
        For production, use a proper geocoding service
        
        Args:
            text: Tweet text
            
        Returns:
            Tuple of (latitude, longitude, place_name) or None
        """
        # Simple location extraction - in production, use proper geocoding
        location_patterns = [
            r'(\d+\.\d+),?\s*(\d+\.\d+)',  # Coordinates
            r'in\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',  # "in City"
            r'at\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',  # "at City"
        ]
        
        for pattern in location_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                if len(match.groups()) == 2:  # Coordinates
                    try:
                        lat, lon = float(match.group(1)), float(match.group(2))
                        return lat, lon, f"({lat}, {lon})"
                    except ValueError:
                        continue
                else:  # Place name
                    place = match.group(1)
                    # Mock coordinates for demonstration
                    # In production, use geocoding service
                    return None, None, place
        
        return None
    
    def calculate_semantic_similarity(self, text1: str, text2: str) -> float:
        """
        Calculate semantic similarity between two tweets using TF-IDF
        
        Args:
            text1: First tweet text
            text2: Second tweet text
            
        Returns:
            Similarity score (0-1)
        """
        try:
            # Use cached similarity if available
            cache_key = tuple(sorted([text1, text2]))
            if cache_key in self.similarity_cache:
                return self.similarity_cache[cache_key]
            
            # Handle edge cases
            if not text1.strip() or not text2.strip():
                return 0.0
            
            # Calculate TF-IDF vectors
            tfidf_matrix = self.tfidf_vectorizer.fit_transform([text1, text2])
            
            # Check if matrix has any non-zero elements
            if tfidf_matrix.nnz == 0:
                # Fallback to simple word overlap
                return self._calculate_word_overlap_similarity(text1, text2)
            
            similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
            
            # Handle NaN values
            if np.isnan(similarity):
                return self._calculate_word_overlap_similarity(text1, text2)
            
            # Cache result
            self.similarity_cache[cache_key] = similarity
            
            return similarity
            
        except Exception as e:
            # Fallback to simple word overlap
            return self._calculate_word_overlap_similarity(text1, text2)
    
    def _calculate_word_overlap_similarity(self, text1: str, text2: str) -> float:
        """Fallback similarity calculation using word overlap"""
        try:
            # Convert to lowercase and split into words
            words1 = set(text1.lower().split())
            words2 = set(text2.lower().split())
            
            if not words1 or not words2:
                return 0.0
            
            # Calculate Jaccard similarity
            intersection = len(words1.intersection(words2))
            union = len(words1.union(words2))
            
            if union == 0:
                return 0.0
            
            return intersection / union
            
        except Exception:
            return 0.0
    
    def find_similar_tweets(self, tweet_text: str, disaster_type: str = None) -> List[Dict]:
        """
        Find tweets similar to the given tweet
        
        Args:
            tweet_text: Tweet text to find similar tweets for
            disaster_type: Optional disaster type filter
            
        Returns:
            List of similar tweets
        """
        similar_tweets = []
        
        for tweet in self.tweet_database:
            # Check disaster type if specified
            if disaster_type and tweet.get('disaster_type') != disaster_type:
                continue
            
            # Calculate similarity
            similarity = self.calculate_semantic_similarity(tweet_text, tweet['text'])
            
            if similarity >= self.similarity_threshold:
                tweet_copy = tweet.copy()
                tweet_copy['similarity'] = similarity
                similar_tweets.append(tweet_copy)
        
        # Sort by similarity
        similar_tweets.sort(key=lambda x: x['similarity'], reverse=True)
        
        return similar_tweets
    
    def cluster_locations(self, tweets: List[Dict]) -> List[List[Dict]]:
        """
        Cluster tweets by geographic location
        
        Args:
            tweets: List of tweets with location data
            
        Returns:
            List of location clusters
        """
        # Extract coordinates
        coordinates = []
        valid_tweets = []
        
        for tweet in tweets:
            if tweet.get('latitude') is not None and tweet.get('longitude') is not None:
                coordinates.append([tweet['latitude'], tweet['longitude']])
                valid_tweets.append(tweet)
        
        if len(coordinates) < 2:
            return [valid_tweets] if valid_tweets else []
        
        # Convert to numpy array
        coords_array = np.array(coordinates)
        
        # Calculate epsilon in degrees (approximate)
        # 1 degree ≈ 111 km
        epsilon_degrees = self.location_radius_km / 111.0
        
        # Perform DBSCAN clustering
        clustering = DBSCAN(
            eps=epsilon_degrees,
            min_samples=self.min_cluster_size
        ).fit(coords_array)
        
        # Group tweets by cluster
        clusters = {}
        for i, label in enumerate(clustering.labels_):
            if label not in clusters:
                clusters[label] = []
            clusters[label].append(valid_tweets[i])
        
        return list(clusters.values())
    
    def analyze_tweet_traffic(self, tweet_text: str, latitude: float = None, 
                            longitude: float = None, timestamp: datetime = None) -> Dict:
        """
        Analyze tweet traffic and provide confidence level
        
        Args:
            tweet_text: Tweet text to analyze
            latitude: Tweet latitude (optional)
            longitude: Tweet longitude (optional)
            timestamp: Tweet timestamp (optional)
            
        Returns:
            Analysis results with confidence level
        """
        # Step 1: Predict if it's a disaster tweet
        disaster_pred, disaster_conf = self.predict_disaster(tweet_text)
        
        if disaster_pred != 1:
            return {
                'is_disaster': False,
                'confidence': 0.0,
                'reason': 'Not classified as disaster tweet',
                'similar_tweets': [],
                'similar_tweets_count': 0,
                'location_clusters': [],
                'analysis_details': {}
            }
        
        # Step 2: Extract disaster type (simplified)
        disaster_type = self._extract_disaster_type(tweet_text)
        
        # Step 3: Find similar tweets
        similar_tweets = self.find_similar_tweets(tweet_text, disaster_type)
        
        # Step 4: Analyze location clustering
        location_analysis = self._analyze_location_patterns(similar_tweets, latitude, longitude)
        
        # Step 5: Analyze temporal patterns
        temporal_analysis = self._analyze_temporal_patterns(similar_tweets, timestamp)
        
        # Step 6: Calculate overall confidence
        confidence = self._calculate_confidence(
            disaster_conf, similar_tweets, location_analysis, temporal_analysis
        )
        
        # Step 7: Add tweet to database
        tweet_data = {
            'text': tweet_text,
            'latitude': latitude,
            'longitude': longitude,
            'timestamp': timestamp or datetime.now(),
            'disaster_type': disaster_type,
            'disaster_confidence': disaster_conf,
            'similarity_score': 1.0  # Self-similarity
        }
        self.tweet_database.append(tweet_data)
        
        return {
            'is_disaster': True,
            'confidence': confidence,
            'disaster_type': disaster_type,
            'disaster_confidence': disaster_conf,
            'similar_tweets_count': len(similar_tweets),
            'similar_tweets': similar_tweets[:5],  # Top 5 similar
            'location_clusters': location_analysis['clusters'],
            'temporal_pattern': temporal_analysis['pattern'],
            'analysis_details': {
                'location_analysis': location_analysis,
                'temporal_analysis': temporal_analysis,
                'volume_score': len(similar_tweets) / 10.0,  # Normalized
                'geographic_concentration': location_analysis['concentration_score'],
                'temporal_concentration': temporal_analysis['concentration_score']
            },
            'reason': self._generate_confidence_reason(confidence, similar_tweets, location_analysis, temporal_analysis)
        }
    
    def _extract_disaster_type(self, text: str) -> str:
        """Extract disaster type from tweet text"""
        text_lower = text.lower()
        
        if any(word in text_lower for word in ['flood', 'flooded', 'flooding', 'tsunami', 'water']):
            return 'Flood'
        elif any(word in text_lower for word in ['earthquake', 'quake', 'tremor', 'seismic']):
            return 'Earthquake'
        elif any(word in text_lower for word in ['fire', 'wildfire', 'blaze', 'burning']):
            return 'Fire'
        elif any(word in text_lower for word in ['storm', 'tornado', 'hurricane', 'cyclone']):
            return 'Storm'
        elif any(word in text_lower for word in ['landslide', 'avalanche', 'mudslide']):
            return 'Landslide'
        else:
            return 'Other'
    
    def _analyze_location_patterns(self, similar_tweets: List[Dict], 
                                 current_lat: float = None, 
                                 current_lon: float = None) -> Dict:
        """Analyze geographic patterns of similar tweets"""
        if not similar_tweets:
            return {
                'clusters': [],
                'concentration_score': 0.0,
                'nearby_tweets': 0,
                'geographic_spread': 'none'
            }
        
        # Cluster locations
        clusters = self.cluster_locations(similar_tweets)
        
        # Calculate concentration score
        total_tweets = len(similar_tweets)
        if total_tweets == 0:
            concentration_score = 0.0
        else:
            # Higher score if tweets are concentrated in fewer clusters
            concentration_score = len(clusters) / max(total_tweets, 1)
            concentration_score = 1.0 - min(concentration_score, 1.0)
        
        # Count nearby tweets
        nearby_tweets = 0
        if current_lat is not None and current_lon is not None:
            for tweet in similar_tweets:
                if tweet.get('latitude') and tweet.get('longitude'):
                    distance = geodesic(
                        (current_lat, current_lon),
                        (tweet['latitude'], tweet['longitude'])
                    ).kilometers
                    if distance <= self.location_radius_km:
                        nearby_tweets += 1
        
        # Determine geographic spread
        if len(clusters) == 0:
            spread = 'none'
        elif len(clusters) == 1:
            spread = 'concentrated'
        elif len(clusters) <= 3:
            spread = 'moderate'
        else:
            spread = 'dispersed'
        
        return {
            'clusters': clusters,
            'concentration_score': concentration_score,
            'nearby_tweets': nearby_tweets,
            'geographic_spread': spread
        }
    
    def _analyze_temporal_patterns(self, similar_tweets: List[Dict], 
                                 current_time: datetime = None) -> Dict:
        """Analyze temporal patterns of similar tweets"""
        if not similar_tweets or not current_time:
            return {
                'pattern': 'none',
                'concentration_score': 0.0,
                'recent_tweets': 0,
                'time_distribution': 'unknown'
            }
        
        # Count recent tweets
        recent_tweets = 0
        time_differences = []
        
        for tweet in similar_tweets:
            if tweet.get('timestamp'):
                time_diff = abs((current_time - tweet['timestamp']).total_seconds() / 3600)
                time_differences.append(time_diff)
                if time_diff <= self.time_window_hours:
                    recent_tweets += 1
        
        # Calculate temporal concentration
        if time_differences:
            avg_time_diff = np.mean(time_differences)
            concentration_score = 1.0 / (1.0 + avg_time_diff / self.time_window_hours)
        else:
            concentration_score = 0.0
        
        # Determine temporal pattern
        if recent_tweets == 0:
            pattern = 'none'
        elif recent_tweets <= 2:
            pattern = 'sparse'
        elif recent_tweets <= 5:
            pattern = 'moderate'
        else:
            pattern = 'intense'
        
        # Determine time distribution
        if not time_differences:
            distribution = 'unknown'
        elif np.std(time_differences) < 2:  # Within 2 hours
            distribution = 'concentrated'
        elif np.std(time_differences) < 12:  # Within 12 hours
            distribution = 'moderate'
        else:
            distribution = 'spread'
        
        return {
            'pattern': pattern,
            'concentration_score': concentration_score,
            'recent_tweets': recent_tweets,
            'time_distribution': distribution
        }
    
    def _calculate_confidence(self, disaster_conf: float, similar_tweets: List[Dict],
                            location_analysis: Dict, temporal_analysis: Dict) -> float:
        """Calculate overall confidence level"""
        # Base confidence from disaster prediction
        base_confidence = disaster_conf
        
        # Volume factor (more similar tweets = higher confidence)
        volume_factor = min(len(similar_tweets) / 5.0, 1.0)  # Cap at 5 tweets
        
        # Geographic concentration factor
        geo_factor = location_analysis['concentration_score']
        
        # Temporal concentration factor
        temp_factor = temporal_analysis['concentration_score']
        
        # Nearby tweets factor
        nearby_factor = min(location_analysis['nearby_tweets'] / 3.0, 1.0)
        
        # Weighted combination
        confidence = (
            base_confidence * 0.4 +
            volume_factor * 0.2 +
            geo_factor * 0.2 +
            temp_factor * 0.1 +
            nearby_factor * 0.1
        )
        
        return min(confidence, 1.0)
    
    def _generate_confidence_reason(self, confidence: float, similar_tweets: List[Dict],
                                  location_analysis: Dict, temporal_analysis: Dict) -> str:
        """Generate human-readable reason for confidence level"""
        reasons = []
        
        if len(similar_tweets) > 0:
            reasons.append(f"{len(similar_tweets)} similar disaster tweets detected")
        
        if location_analysis['nearby_tweets'] > 0:
            reasons.append(f"{location_analysis['nearby_tweets']} tweets from nearby locations")
        
        if location_analysis['geographic_spread'] == 'concentrated':
            reasons.append("high geographic concentration")
        
        if temporal_analysis['pattern'] == 'intense':
            reasons.append("high temporal concentration")
        
        if confidence >= 0.8:
            level = "HIGH"
        elif confidence >= 0.6:
            level = "MODERATE"
        elif confidence >= 0.4:
            level = "LOW"
        else:
            level = "VERY LOW"
        
        if reasons:
            return f"{level} confidence: {', '.join(reasons)}"
        else:
            return f"{level} confidence: isolated disaster tweet"
    
    def load_sample_data(self, csv_path: str = "tweets.csv"):
        """Load sample data from CSV file"""
        try:
            df = pd.read_csv(csv_path)
            df = df[['text', 'target']].dropna()
            
            # Convert to our format
            for idx, row in df.head(100).iterrows():  # Load first 100 tweets
                tweet_data = {
                    'text': row['text'],
                    'latitude': None,
                    'longitude': None,
                    'timestamp': datetime.now() - timedelta(hours=np.random.randint(0, 24)),
                    'disaster_type': self._extract_disaster_type(row['text']),
                    'disaster_confidence': 0.8 if row['target'] == 1 else 0.2,
                    'similarity_score': 1.0
                }
                
                # Add mock location for some tweets
                if np.random.random() > 0.7:  # 30% chance
                    tweet_data['latitude'] = 20.0 + np.random.random() * 10
                    tweet_data['longitude'] = 70.0 + np.random.random() * 10
                
                self.tweet_database.append(tweet_data)
            
            # Add some synthetic disaster tweets for better testing
            self._add_synthetic_disaster_tweets()
            
            print(f"✅ Loaded {len(self.tweet_database)} sample tweets")
            
        except Exception as e:
            print(f"❌ Error loading sample data: {e}")
            # Add synthetic data even if CSV loading fails
            self._add_synthetic_disaster_tweets()
    
    def _add_synthetic_disaster_tweets(self):
        """Add synthetic disaster tweets for better testing"""
        synthetic_tweets = [
            # Mumbai earthquake cluster
            {'text': 'Major earthquake in Mumbai! Buildings shaking!', 'lat': 19.0760, 'lon': 72.8777, 'time': -5},
            {'text': 'Earthquake hits Mumbai! Everything is shaking!', 'lat': 19.0760, 'lon': 72.8777, 'time': -3},
            {'text': 'Mumbai earthquake damage! Buildings collapsing!', 'lat': 19.0760, 'lon': 72.8777, 'time': -1},
            
            # Delhi flood cluster
            {'text': 'Flood warning in Delhi! Heavy rains!', 'lat': 28.7041, 'lon': 77.1025, 'time': -2},
            {'text': 'Delhi flooding! Roads underwater!', 'lat': 28.7041, 'lon': 77.1025, 'time': -1},
            
            # Chennai fire cluster
            {'text': 'Fire in Chennai mall! Emergency services!', 'lat': 13.0827, 'lon': 80.2707, 'time': -1},
            {'text': 'Chennai mall fire! Firefighters on scene!', 'lat': 13.0827, 'lon': 80.2707, 'time': -30},
        ]
        
        for tweet in synthetic_tweets:
            tweet_data = {
                'text': tweet['text'],
                'latitude': tweet['lat'],
                'longitude': tweet['lon'],
                'timestamp': datetime.now() + timedelta(minutes=tweet['time']),
                'disaster_type': self._extract_disaster_type(tweet['text']),
                'disaster_confidence': 0.9,
                'similarity_score': 1.0
            }
            self.tweet_database.append(tweet_data)
    
    def get_analysis_summary(self) -> Dict:
        """Get summary of all analyses"""
        if not self.tweet_database:
            return {"message": "No tweets analyzed yet"}
        
        disaster_tweets = [t for t in self.tweet_database if t.get('disaster_confidence', 0) > 0.5]
        
        return {
            'total_tweets': len(self.tweet_database),
            'disaster_tweets': len(disaster_tweets),
            'disaster_types': self._get_disaster_type_distribution(),
            'geographic_clusters': len(self.location_clusters),
            'average_confidence': np.mean([t.get('disaster_confidence', 0) for t in disaster_tweets]) if disaster_tweets else 0,
            'recent_activity': self._get_recent_activity()
        }
    
    def _get_disaster_type_distribution(self) -> Dict:
        """Get distribution of disaster types"""
        types = {}
        for tweet in self.tweet_database:
            disaster_type = tweet.get('disaster_type', 'Unknown')
            types[disaster_type] = types.get(disaster_type, 0) + 1
        return types
    
    def _get_recent_activity(self) -> Dict:
        """Get recent activity summary"""
        now = datetime.now()
        recent_tweets = [
            t for t in self.tweet_database 
            if (now - t.get('timestamp', now)).total_seconds() <= 3600  # Last hour
        ]
        
        return {
            'last_hour': len(recent_tweets),
            'last_24_hours': len([t for t in self.tweet_database 
                                if (now - t.get('timestamp', now)).total_seconds() <= 86400])
        }
    
    def save_model(self, filepath: str):
        """Save the analyzer state"""
        state = {
            'tweet_database': self.tweet_database,
            'location_clusters': self.location_clusters,
            'similarity_cache': self.similarity_cache,
            'configuration': {
                'similarity_threshold': self.similarity_threshold,
                'location_radius_km': self.location_radius_km,
                'min_cluster_size': self.min_cluster_size,
                'time_window_hours': self.time_window_hours
            }
        }
        
        with open(filepath, 'wb') as f:
            pickle.dump(state, f)
        
        print(f"✅ Model saved to {filepath}")
    
    def load_model(self, filepath: str):
        """Load the analyzer state"""
        try:
            with open(filepath, 'rb') as f:
                state = pickle.load(f)
            
            self.tweet_database = state['tweet_database']
            self.location_clusters = state['location_clusters']
            self.similarity_cache = state['similarity_cache']
            
            config = state['configuration']
            self.similarity_threshold = config['similarity_threshold']
            self.location_radius_km = config['location_radius_km']
            self.min_cluster_size = config['min_cluster_size']
            self.time_window_hours = config['time_window_hours']
            
            print(f"✅ Model loaded from {filepath}")
            
        except Exception as e:
            print(f"❌ Error loading model: {e}")


# Example usage and testing
def main():
    """Example usage of the Tweet Traffic Analyzer"""
    
    # Initialize analyzer
    analyzer = TweetTrafficAnalyzer()
    
    # Load sample data
    analyzer.load_sample_data()
    
    # Test tweets
    test_tweets = [
        {
            'text': 'Major earthquake hits Mumbai! Buildings shaking everywhere!',
            'lat': 19.0760,
            'lon': 72.8777,
            'expected_confidence': 'high'
        },
        {
            'text': 'Flood warning in Delhi area. Heavy rains causing waterlogging.',
            'lat': 28.7041,
            'lon': 77.1025,
            'expected_confidence': 'moderate'
        },
        {
            'text': 'Fire broke out in Chennai shopping mall. Firefighters on scene.',
            'lat': 13.0827,
            'lon': 80.2707,
            'expected_confidence': 'moderate'
        },
        {
            'text': 'Just had a great lunch at the new restaurant!',
            'lat': None,
            'lon': None,
            'expected_confidence': 'low'
        }
    ]
    
    print("🔍 Testing Tweet Traffic Analyzer")
    print("=" * 50)
    
    for i, test_tweet in enumerate(test_tweets, 1):
        print(f"\n📝 Test Tweet {i}: {test_tweet['text']}")
        print(f"📍 Location: {test_tweet['lat']}, {test_tweet['lon']}")
        
        # Analyze tweet
        result = analyzer.analyze_tweet_traffic(
            tweet_text=test_tweet['text'],
            latitude=test_tweet['lat'],
            longitude=test_tweet['lon']
        )
        
        print(f"🚨 Is Disaster: {result['is_disaster']}")
        print(f"📊 Confidence: {result['confidence']:.2%}")
        print(f"🏷️ Disaster Type: {result.get('disaster_type', 'N/A')}")
        print(f"🔗 Similar Tweets: {result['similar_tweets_count']}")
        print(f"💡 Reason: {result['reason']}")
        
        if result['similar_tweets']:
            print("📋 Top Similar Tweets:")
            for j, similar in enumerate(result['similar_tweets'][:3], 1):
                print(f"  {j}. {similar['text'][:60]}... (similarity: {similar['similarity']:.2f})")
        
        print("-" * 50)
    
    # Get summary
    summary = analyzer.get_analysis_summary()
    print(f"\n📈 Analysis Summary:")
    print(f"Total Tweets: {summary['total_tweets']}")
    print(f"Disaster Tweets: {summary['disaster_tweets']}")
    print(f"Disaster Types: {summary['disaster_types']}")
    print(f"Average Confidence: {summary['average_confidence']:.2%}")
    print(f"Recent Activity: {summary['recent_activity']}")


if __name__ == "__main__":
    main()
