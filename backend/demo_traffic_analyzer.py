#!/usr/bin/env python3
"""
Demo script for Tweet Traffic Analyzer

This script demonstrates how to use the TweetTrafficAnalyzer class
to analyze disaster tweets and get confidence levels based on:
- Tweet similarity
- Location clustering  
- Temporal patterns
- Volume analysis
"""

import sys
import os
from datetime import datetime, timedelta
import numpy as np

# Add current directory to path to import our analyzer
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from tweet_traffic_analyzer import TweetTrafficAnalyzer

def create_sample_dataset():
    """Create a sample dataset for demonstration"""
    sample_tweets = [
        # High confidence scenario - multiple similar tweets from same location
        {
            'text': 'Major earthquake in Mumbai! Buildings shaking violently!',
            'lat': 19.0760, 'lon': 72.8777, 'time': datetime.now() - timedelta(minutes=5)
        },
        {
            'text': 'Earthquake hits Mumbai! Everything is shaking!',
            'lat': 19.0760, 'lon': 72.8777, 'time': datetime.now() - timedelta(minutes=3)
        },
        {
            'text': 'Massive earthquake in Mumbai area! Buildings collapsing!',
            'lat': 19.0760, 'lon': 72.8777, 'time': datetime.now() - timedelta(minutes=1)
        },
        
        # Moderate confidence - similar tweets from nearby locations
        {
            'text': 'Flood warning in Delhi! Heavy rains causing chaos!',
            'lat': 28.7041, 'lon': 77.1025, 'time': datetime.now() - timedelta(hours=1)
        },
        {
            'text': 'Flooding in Delhi area! Roads are underwater!',
            'lat': 28.7041, 'lon': 77.1025, 'time': datetime.now() - timedelta(minutes=30)
        },
        
        # Low confidence - isolated tweet
        {
            'text': 'Fire broke out in Chennai shopping mall!',
            'lat': 13.0827, 'lon': 80.2707, 'time': datetime.now() - timedelta(hours=2)
        },
        
        # Non-disaster tweet
        {
            'text': 'Had a great lunch at the new restaurant!',
            'lat': None, 'lon': None, 'time': datetime.now()
        }
    ]
    return sample_tweets

def demo_basic_analysis():
    """Demonstrate basic tweet analysis"""
    print("🚀 Tweet Traffic Analyzer Demo")
    print("=" * 50)
    
    # Initialize analyzer
    print("📦 Initializing Tweet Traffic Analyzer...")
    analyzer = TweetTrafficAnalyzer()
    
    # Load sample data
    print("📊 Loading sample dataset...")
    sample_tweets = create_sample_dataset()
    
    # Add sample tweets to database
    for tweet in sample_tweets:
        analyzer.tweet_database.append({
            'text': tweet['text'],
            'latitude': tweet['lat'],
            'longitude': tweet['lon'],
            'timestamp': tweet['time'],
            'disaster_type': analyzer._extract_disaster_type(tweet['text']),
            'disaster_confidence': 0.8 if 'earthquake' in tweet['text'].lower() or 'flood' in tweet['text'].lower() or 'fire' in tweet['text'].lower() else 0.2,
            'similarity_score': 1.0
        })
    
    # Lower similarity threshold for better demo results
    analyzer.similarity_threshold = 0.3
    
    print(f"✅ Loaded {len(sample_tweets)} sample tweets")
    print()
    
    return analyzer

def demo_confidence_levels(analyzer):
    """Demonstrate different confidence levels"""
    print("📊 Confidence Level Analysis")
    print("=" * 50)
    
    # Test scenarios
    test_scenarios = [
        {
            'name': 'High Confidence Scenario',
            'description': 'Multiple similar disaster tweets from same location',
            'tweet': 'Earthquake in Mumbai! Buildings are shaking!',
            'lat': 19.0760, 'lon': 72.8777,
            'expected': 'HIGH'
        },
        {
            'name': 'Moderate Confidence Scenario', 
            'description': 'Similar disaster tweets from nearby locations',
            'tweet': 'Flood warning in Delhi! Heavy rains!',
            'lat': 28.7041, 'lon': 77.1025,
            'expected': 'MODERATE'
        },
        {
            'name': 'Low Confidence Scenario',
            'description': 'Isolated disaster tweet',
            'tweet': 'Fire in Chennai mall! Emergency services called!',
            'lat': 13.0827, 'lon': 80.2707,
            'expected': 'LOW'
        },
        {
            'name': 'Non-Disaster Scenario',
            'description': 'Regular tweet (should have low confidence)',
            'tweet': 'Just had a great lunch at the new restaurant!',
            'lat': None, 'lon': None,
            'expected': 'LOW'
        }
    ]
    
    for i, scenario in enumerate(test_scenarios, 1):
        print(f"\n🔍 Test {i}: {scenario['name']}")
        print(f"📝 Description: {scenario['description']}")
        print(f"🐦 Tweet: {scenario['tweet']}")
        print(f"📍 Location: {scenario['lat']}, {scenario['lon']}")
        
        # Analyze tweet
        result = analyzer.analyze_tweet_traffic(
            tweet_text=scenario['tweet'],
            latitude=scenario['lat'],
            longitude=scenario['lon']
        )
        
        # Display results
        print(f"🚨 Is Disaster: {result['is_disaster']}")
        print(f"📊 Confidence: {result['confidence']:.2%}")
        print(f"🏷️ Disaster Type: {result.get('disaster_type', 'N/A')}")
        print(f"🔗 Similar Tweets: {result['similar_tweets_count']}")
        print(f"💡 Reason: {result['reason']}")
        
        # Show similar tweets if any
        if result['similar_tweets']:
            print("📋 Similar Tweets Found:")
            for j, similar in enumerate(result['similar_tweets'][:3], 1):
                print(f"  {j}. {similar['text'][:50]}... (similarity: {similar['similarity']:.2f})")
        
        print("-" * 50)

def demo_location_clustering(analyzer):
    """Demonstrate location clustering analysis"""
    print("\n🗺️ Location Clustering Analysis")
    print("=" * 50)
    
    # Create tweets with different geographic patterns
    location_tweets = [
        # Cluster 1: Mumbai area
        {'text': 'Earthquake in Mumbai!', 'lat': 19.0760, 'lon': 72.8777},
        {'text': 'Buildings shaking in Mumbai!', 'lat': 19.0760, 'lon': 72.8777},
        {'text': 'Mumbai earthquake damage!', 'lat': 19.0760, 'lon': 72.8777},
        
        # Cluster 2: Delhi area  
        {'text': 'Flood in Delhi!', 'lat': 28.7041, 'lon': 77.1025},
        {'text': 'Delhi flooding!', 'lat': 28.7041, 'lon': 77.1025},
        
        # Isolated tweet
        {'text': 'Fire in Chennai!', 'lat': 13.0827, 'lon': 80.2707}
    ]
    
    print("📍 Analyzing geographic patterns...")
    
    for tweet in location_tweets:
        result = analyzer.analyze_tweet_traffic(
            tweet_text=tweet['text'],
            latitude=tweet['lat'],
            longitude=tweet['lon']
        )
        
        if result['is_disaster']:
            location_analysis = result['analysis_details']['location_analysis']
            print(f"\n🐦 Tweet: {tweet['text']}")
            print(f"📍 Location: {tweet['lat']}, {tweet['lon']}")
            print(f"🌍 Geographic Spread: {location_analysis['geographic_spread']}")
            print(f"📊 Concentration Score: {location_analysis['concentration_score']:.2f}")
            print(f"🔗 Nearby Tweets: {location_analysis['nearby_tweets']}")
            print(f"📈 Location Clusters: {len(location_analysis['clusters'])}")

def demo_temporal_analysis(analyzer):
    """Demonstrate temporal pattern analysis"""
    print("\n⏰ Temporal Pattern Analysis")
    print("=" * 50)
    
    # Create tweets with different temporal patterns
    now = datetime.now()
    
    # Recent intense activity
    recent_tweets = [
        {'text': 'Earthquake in Mumbai!', 'time': now - timedelta(minutes=5)},
        {'text': 'Buildings shaking!', 'time': now - timedelta(minutes=3)},
        {'text': 'Emergency services called!', 'time': now - timedelta(minutes=1)}
    ]
    
    # Older scattered activity
    old_tweets = [
        {'text': 'Flood warning in Delhi!', 'time': now - timedelta(hours=12)},
        {'text': 'Heavy rains!', 'time': now - timedelta(hours=8)},
        {'text': 'Roads flooded!', 'time': now - timedelta(hours=4)}
    ]
    
    print("🕐 Analyzing temporal patterns...")
    
    # Test recent intense pattern
    print("\n📊 Recent Intense Activity Pattern:")
    for tweet in recent_tweets:
        result = analyzer.analyze_tweet_traffic(
            tweet_text=tweet['text'],
            timestamp=tweet['time']
        )
        
        if result['is_disaster']:
            temporal_analysis = result['analysis_details']['temporal_analysis']
            print(f"🐦 Tweet: {tweet['text']}")
            print(f"⏰ Time: {tweet['time'].strftime('%H:%M')}")
            print(f"📈 Pattern: {temporal_analysis['pattern']}")
            print(f"📊 Concentration: {temporal_analysis['concentration_score']:.2f}")
            print(f"🕐 Distribution: {temporal_analysis['time_distribution']}")
    
    # Test older scattered pattern
    print("\n📊 Older Scattered Activity Pattern:")
    for tweet in old_tweets:
        result = analyzer.analyze_tweet_traffic(
            tweet_text=tweet['text'],
            timestamp=tweet['time']
        )
        
        if result['is_disaster']:
            temporal_analysis = result['analysis_details']['temporal_analysis']
            print(f"🐦 Tweet: {tweet['text']}")
            print(f"⏰ Time: {tweet['time'].strftime('%H:%M')}")
            print(f"📈 Pattern: {temporal_analysis['pattern']}")
            print(f"📊 Concentration: {temporal_analysis['concentration_score']:.2f}")
            print(f"🕐 Distribution: {temporal_analysis['time_distribution']}")

def demo_volume_analysis(analyzer):
    """Demonstrate volume-based analysis"""
    print("\n📈 Volume Analysis")
    print("=" * 50)
    
    # Create different volume scenarios
    scenarios = [
        {
            'name': 'High Volume Scenario',
            'tweets': [
                'Earthquake in Mumbai!', 'Buildings shaking!', 'Emergency called!',
                'Mumbai earthquake!', 'Buildings damaged!', 'Rescue teams!',
                'Major earthquake!', 'Infrastructure damage!', 'Evacuation needed!'
            ]
        },
        {
            'name': 'Medium Volume Scenario', 
            'tweets': [
                'Flood in Delhi!', 'Heavy rains!', 'Roads flooded!',
                'Delhi flooding!', 'Water everywhere!'
            ]
        },
        {
            'name': 'Low Volume Scenario',
            'tweets': [
                'Fire in Chennai mall!', 'Emergency services!'
            ]
        }
    ]
    
    for scenario in scenarios:
        print(f"\n🔍 {scenario['name']}:")
        
        # Add tweets to database first
        for tweet_text in scenario['tweets']:
            analyzer.tweet_database.append({
                'text': tweet_text,
                'latitude': 19.0760,  # Same location for volume analysis
                'longitude': 72.8777,
                'timestamp': datetime.now(),
                'disaster_type': analyzer._extract_disaster_type(tweet_text),
                'disaster_confidence': 0.9,  # Higher confidence for synthetic data
                'similarity_score': 1.0
            })
        
        # Test with a new similar tweet
        test_tweet = f"New earthquake incident in Mumbai!"
        result = analyzer.analyze_tweet_traffic(
            tweet_text=test_tweet,
            latitude=19.0760,
            longitude=72.8777
        )
        
        print(f"🐦 Test Tweet: {test_tweet}")
        print(f"📊 Confidence: {result['confidence']:.2%}")
        print(f"🔗 Similar Tweets: {result['similar_tweets_count']}")
        
        if result['is_disaster'] and 'analysis_details' in result:
            print(f"📈 Volume Score: {result['analysis_details'].get('volume_score', 0):.2f}")
        else:
            print(f"📈 Volume Score: 0.00 (not a disaster tweet)")

def demo_summary_and_insights(analyzer):
    """Show summary and insights"""
    print("\n📊 Analysis Summary and Insights")
    print("=" * 50)
    
    summary = analyzer.get_analysis_summary()
    
    print(f"📈 Total Tweets Analyzed: {summary['total_tweets']}")
    print(f"🚨 Disaster Tweets: {summary['disaster_tweets']}")
    print(f"🏷️ Disaster Types: {summary['disaster_types']}")
    print(f"🌍 Geographic Clusters: {summary['geographic_clusters']}")
    print(f"📊 Average Confidence: {summary['average_confidence']:.2%}")
    print(f"⏰ Recent Activity: {summary['recent_activity']}")
    
    print("\n💡 Key Insights:")
    print("• High confidence when multiple similar tweets from same location")
    print("• Moderate confidence when similar tweets from nearby locations") 
    print("• Low confidence for isolated disaster tweets")
    print("• Temporal concentration increases confidence")
    print("• Volume of similar tweets affects confidence level")

def interactive_demo(analyzer):
    """Interactive demo where user can input tweets"""
    print("\n🎮 Interactive Demo")
    print("=" * 50)
    print("Enter tweets to analyze (type 'quit' to exit):")
    
    while True:
        try:
            tweet = input("\n🐦 Enter tweet: ").strip()
            
            if tweet.lower() in ['quit', 'exit', 'q']:
                break
            
            if not tweet:
                continue
            
            # Get location (optional)
            location_input = input("📍 Enter location (lat,lon) or press Enter to skip: ").strip()
            lat, lon = None, None
            
            if location_input:
                try:
                    lat_str, lon_str = location_input.split(',')
                    lat, lon = float(lat_str.strip()), float(lon_str.strip())
                except:
                    print("⚠️ Invalid location format. Skipping location.")
            
            # Analyze tweet
            print("\n🔍 Analyzing...")
            result = analyzer.analyze_tweet_traffic(
                tweet_text=tweet,
                latitude=lat,
                longitude=lon
            )
            
            # Display results
            print(f"\n📊 Results:")
            print(f"🚨 Is Disaster: {result['is_disaster']}")
            print(f"📈 Confidence: {result['confidence']:.2%}")
            print(f"🏷️ Disaster Type: {result.get('disaster_type', 'N/A')}")
            print(f"🔗 Similar Tweets: {result['similar_tweets_count']}")
            print(f"💡 Reason: {result['reason']}")
            
            if result['similar_tweets']:
                print(f"\n📋 Similar Tweets:")
                for i, similar in enumerate(result['similar_tweets'][:3], 1):
                    print(f"  {i}. {similar['text'][:60]}...")
            
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"❌ Error: {e}")

def main():
    """Main demo function"""
    try:
        # Initialize analyzer
        analyzer = demo_basic_analysis()
        
        # Run different demos
        demo_confidence_levels(analyzer)
        demo_location_clustering(analyzer)
        demo_temporal_analysis(analyzer)
        demo_volume_analysis(analyzer)
        demo_summary_and_insights(analyzer)
        
        # Interactive demo
        interactive_demo(analyzer)
        
        print("\n✅ Demo completed successfully!")
        
    except Exception as e:
        print(f"❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
