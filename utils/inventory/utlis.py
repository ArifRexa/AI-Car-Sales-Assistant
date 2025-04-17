import pandas as pd

df_inventory = pd.read_csv("../data/dummy_vehicle_inventory.csv")


def get_available_models(brand):
    filtered_cars = df_inventory[df_inventory["make"].str.lower() == brand.lower()]
    return (
        filtered_cars.to_dict(orient="records")
        if not filtered_cars.empty
        else "No models available for this brand."
    )


def select_vehicle(user_selection):
    words = user_selection.lower().split()
    for _, row in df_inventory.iterrows():
        if row["model"].lower() in words and row["make"].lower() in words:
            return f"You selected the {row['year']} {row['make']} {row['model']}. It has {row['mileage']} miles and features a {row['engine_type']} engine running on {row['fuel_type']}."
    return "Sorry, I couldn't find that model. Please specify again."


def book_test_drive(user_email, car_model):
    return f"Test drive for {car_model} booked successfully! A confirmation email has been sent to {user_email}."


def schedule_demo(user_email, car_model):
    return f"Demo for {car_model} scheduled successfully! A confirmation email has been sent to {user_email}."
