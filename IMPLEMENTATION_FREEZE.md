# DDSS IMPLEMENTATION FREEZE (3.3)

## Models (core/models.py)

### Category
- id
- slug

### CategoryI18n
- category
- lang
- display_name

### Restaurant
- id
- is_food_place
- rating
- rating_count
- avg_price
- currency

### RestaurantI18n
- restaurant
- lang
- name

### RestaurantCategory
- restaurant
- category

### UserRestaurantState
- user
- restaurant
- state
- updated_at

### Review
- user
- restaurant
- content
- rating
- created_at
- updated_at


---

## URL Routes

/ → home_view

/register → register_view

/restaurants/<id>/ → restaurant_detail_view

/saved → saved_view

/settings → settings_view

/login → login page


---

## Context Variables

### home.html

restaurants  
page_obj  
lang  
sort  
labels  

### restaurant_detail.html

restaurant  
name  
labels  
lang  

### saved.html

fav  
want  
visited  

### settings.html

placeholder page