import folium
from folium.plugins import MarkerCluster, HeatMap
import pandas as pd
import sqlite3
import random
import logging
import os
from datetime import datetime

# Setup logging
logging.basicConfig(
    filename='logs/map.log', 
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

# City coordinates (latitude, longitude)
CITY_COORDINATES = {
    'new-york': (40.7128, -74.0060),
    'los-angeles': (34.0522, -118.2437),
    'chicago': (41.8781, -87.6298),
    'miami': (25.7617, -80.1918),
    'san-francisco': (37.7749, -122.4194),
    'boston': (42.3601, -71.0589),
    'seattle': (47.6062, -122.3321),
    'austin': (30.2672, -97.7431)
}

def generate_random_coordinates(city, count=1):
    """Generate random coordinates within a city area"""
    if city not in CITY_COORDINATES:
        return [(40.7128, -74.0060)]  # Default to NYC
    
    base_lat, base_lon = CITY_COORDINATES[city]
    coordinates = []
    
    for _ in range(count):
        # Add some randomness to coordinates (approx. 10-20km range)
        lat = base_lat + random.uniform(-0.2, 0.2)
        lon = base_lon + random.uniform(-0.2, 0.2)
        coordinates.append((lat, lon))
    
    return coordinates

def clean_price(price_str):
    """Clean price string to numeric value"""
    if isinstance(price_str, (int, float)):
        return float(price_str)
    if isinstance(price_str, str):
        try:
            return float(price_str.replace('$', '').replace(',', ''))
        except:
            return 0
    return 0

def get_property_data(limit=100):
    """Get property data from database"""
    try:
        conn = sqlite3.connect('real_estate.db')
        query = f"""
            SELECT address, price, details, city, scrape_date 
            FROM daily_listings 
            WHERE price IS NOT NULL 
            AND price != '' 
            LIMIT {limit}
        """
        df = pd.read_sql_query(query, conn)
        conn.close()
        return df
    except Exception as e:
        logging.error(f"Database error: {e}")
        return pd.DataFrame()

def create_property_map():
    """Create interactive property map"""
    try:
        # Get property data
        df = get_property_data(50)
        
        if df.empty:
            logging.warning("No property data found for map")
            return None
        
        # Create base map centered on US
        m = folium.Map(
            location=[39.8283, -98.5795], 
            zoom_start=4,
            tiles='OpenStreetMap'
        )
        
        # Add different tile layers
        folium.TileLayer('Stamen Terrain').add_to(m)
        folium.TileLayer('CartoDB positron').add_to(m)
        folium.LayerControl().add_to(m)
        
        # Create marker clusters for each city
        marker_clusters = {}
        for city in df['city'].unique():
            marker_clusters[city] = MarkerCluster(
                name=f'{city.title()} Properties',
                overlay=True
            ).add_to(m)
        
        # Add properties to map
        for _, row in df.iterrows():
            city = row['city']
            price = clean_price(row['price'])
            
            # Generate random coordinates for this city
            coords = generate_random_coordinates(city, 1)[0]
            
            # Determine marker color based on price
            if price > 1000000:
                color = 'red'
                icon_color = 'darkred'
            elif price > 500000:
                color = 'orange'
                icon_color = 'orange'
            else:
                color = 'green'
                icon_color = 'green'
            
            # Create popup content
            popup_html = f"""
            <div style="width: 250px;">
                <h3 style="color: {color}; margin: 5px 0;">🏠 {city.title()}</h3>
                <p><strong>Price:</strong> ${price:,.0f}</p>
                <p><strong>Address:</strong> {row['address']}</p>
                <p><strong>Details:</strong> {row['details']}</p>
                <p><strong>Date:</strong> {row['scrape_date']}</p>
            </div>
            """
            
            # Create marker
            folium.Marker(
                location=coords,
                popup=folium.Popup(popup_html, max_width=300),
                tooltip=f"${price:,.0f} - {city.title()}",
                icon=folium.Icon(
                    color=icon_color,
                    icon='home',
                    prefix='fa'
                )
            ).add_to(marker_clusters[city])
        
        # Add heatmap layer
        heat_data = []
        for _, row in df.iterrows():
            city = row['city']
            price = clean_price(row['price'])
            coords = generate_random_coordinates(city, 1)[0]
            weight = min(price / 500000, 10)  # Normalize for heatmap
            heat_data.append([coords[0], coords[1], weight])
        
        HeatMap(
            heat_data,
            name='Price Heatmap',
            min_opacity=0.2,
            max_zoom=18,
            radius=15,
            blur=10,
            gradient={0.4: 'blue', 0.65: 'lime', 1: 'red'}
        ).add_to(m)
        
        # Add measure control
        folium.plugins.MeasureControl().add_to(m)
        
        # Add fullscreen control
        folium.plugins.Fullscreen().add_to(m)
        
        # Save map
        os.makedirs('templates/maps', exist_ok=True)
        map_path = 'templates/maps/property_map.html'
        m.save(map_path)
        
        logging.info(f"Property map created successfully: {map_path}")
        return map_path
        
    except Exception as e:
        logging.error(f"Error creating map: {e}")
        return None

def create_city_comparison_map():
    """Create map showing average prices by city"""
    try:
        df = get_property_data(200)
        
        if df.empty:
            return None
        
        # Calculate average price by city
        city_stats = []
        for city, group in df.groupby('city'):
            avg_price = group['price'].apply(clean_price).mean()
            city_stats.append({
                'city': city,
                'avg_price': avg_price,
                'count': len(group)
            })
        
        # Create map
        m = folium.Map(location=[39.8283, -98.5795], zoom_start=4)
        
        # Add city markers
        for stats in city_stats:
            city = stats['city']
            avg_price = stats['avg_price']
            count = stats['count']
            
            if city in CITY_COORDINATES:
                coords = CITY_COORDINATES[city]
                
                # Size based on average price
                radius = min(max(avg_price / 50000, 5), 20)
                
                # Color based on price range
                if avg_price > 800000:
                    color = 'red'
                elif avg_price > 500000:
                    color = 'orange'
                else:
                    color = 'green'
                
                # Create circle marker
                folium.CircleMarker(
                    location=coords,
                    radius=radius,
                    popup=f"""
                    <b>{city.title()}</b><br>
                    Avg Price: ${avg_price:,.0f}<br>
                    Properties: {count}
                    """,
                    tooltip=f"{city.title()}: ${avg_price:,.0f}",
                    color=color,
                    fill=True,
                    fillColor=color,
                    fillOpacity=0.6
                ).add_to(m)
        
        # Save map
        map_path = 'templates/maps/city_comparison_map.html'
        m.save(map_path)
        
        return map_path
        
    except Exception as e:
        logging.error(f"Error creating city comparison map: {e}")
        return None

# Test function
def test_map_creation():
    """Test map creation"""
    print("🗺️ Testing map creation...")
    
    # Create property map
    property_map = create_property_map()
    if property_map:
        print(f"✅ Property map created: {property_map}")
    else:
        print("❌ Failed to create property map")
    
    # Create city comparison map
    city_map = create_city_comparison_map()
    if city_map:
        print(f"✅ City comparison map created: {city_map}")
    else:
        print("❌ Failed to create city comparison map")

if __name__ == "__main__":
    test_map_creation()