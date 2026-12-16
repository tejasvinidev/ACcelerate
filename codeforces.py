import requests
def get_user_info(handle):
    url = f"https://codeforces.com/api/user.info?handles={handle}"
    try:
        response = requests.get(url, timeout=10)
        data = response.json()
        if data["status"] == "OK":
            user = data["result"][0]
            return {
                "handle": user["handle"],
                "rating": user.get("rating", "Unrated"),
                "rank": user.get("rank", "Unranked"),
                "max_rating": user.get("maxRating", "Unrated"),
                "max_rank": user.get("maxRank", "Unranked")
            }
        else:
            return{"error": data["comment"]}
    except requests.exceptions.Timeout:
        return {"error": "Request timed out."}
    except requests.exceptions.ConnectionError:
        return {"error": "Check your internet connection."}
    except requests.exceptions.JSONDecodeError:
        return {"error": "Response contains invalid JSON."}

if __name__ == "__main__":
    handle = input("Enter Codeforces handle: ")
    result = get_user_info(handle)
    print(result)