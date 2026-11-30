# General & Menu
MSG_GOODBYE = "Goodbye!"
ERR_INVALID_MENU_OPTION = "Error: Invalid menu option."
ERR_INVALID_YN = "Error: Please enter Y or N."
ERR_INVALID_STATUS = "Error: Invalid game status."

# FR-01: Add game
MSG_GAME_ADDED = "Game added successfully."
ERR_TITLE_EMPTY = "Error: Game title cannot be empty."
ERR_TITLE_TOO_LONG = "Error: Game title cannot exceed 100 characters."
ERR_TITLE_DUPLICATE = "Error: A game with this title already exists."

# FR-02: Rename game
MSG_GAME_RENAMED = "Game renamed successfully."
MSG_TITLE_UNCHANGED = "Game title is unchanged."
ERR_GAME_NOT_FOUND = "Error: Game not found."

# FR-03: Remove game
PROMPT_CONFIRM_REMOVE_GAME = "Are you sure you want to remove this game? (Y/N)"
MSG_GAME_REMOVED = "Game removed successfully."
MSG_OPERATION_CANCELLED = "Operation cancelled."

# FR-04: Add tag
MSG_TAG_ADDED = "Tag added successfully."
ERR_TAG_EMPTY = "Error: Tag cannot be empty."
ERR_TAG_TOO_LONG = "Error: Tag cannot exceed 30 characters."
ERR_TAG_DUPLICATE = "Error: This tag is already assigned to the game."

# FR-05: Remove tag
MSG_TAG_REMOVED = "Tag removed successfully."
ERR_TAG_NOT_ASSIGNED = "Error: Tag is not assigned to this game."

# FR-06: Update game status
PROMPT_CONFIRM_RESET_PROGRESS = (
    "Resetting progress will remove playing time and rating. Continue? (Y/N)"
)
MSG_STATUS_UPDATED = "Game status updated successfully."
MSG_PROGRESS_RESET = "Game progress reset successfully."
MSG_STATUS_ALREADY_SET = "Game already has this status."
ERR_INVALID_STATUS_TRANSITION = "Error: Invalid status transition."
ERR_START_WITH_PLAYING_TIME = (
    "Error: To start this game, register playing time using menu option 7."
)

# FR-07: Register playing time
MSG_PLAYING_TIME_REGISTERED = "Playing time registered successfully."
ERR_PLAYING_TIME_NOT_INT = "Error: Playing time must be an integer."
ERR_SESSION_DURATION_RANGE = (
    "Error: Session duration must be between 1 and 1440 minutes."
)
ERR_MAX_PLAYING_TIME_EXCEEDED = "Error: Maximum accumulated playing time exceeded."
ERR_REGISTER_TIME_REQUIRES_PLAYING = (
    "Error: Change the game status to Playing before registering playing time."
)

# FR-08: Rate game
MSG_GAME_RATED = "Game rated successfully."
MSG_RATING_REMOVED = "Rating removed successfully."
MSG_NO_RATING_TO_REMOVE = "Game has no rating to remove."
ERR_RATING_NOT_INT = "Error: Rating must be an integer."
ERR_RATING_RANGE = "Error: Rating must be between 1 and 10, or 0 to remove it."
ERR_RATE_UNSTARTED_GAME = (
    "Error: A game that has not been started cannot be rated."
)

# FR-09: Manage favourites
MSG_ADDED_TO_FAVOURITES = "Game added to favourites."
MSG_REMOVED_FROM_FAVOURITES = "Game removed from favourites."
MSG_ALREADY_FAVOURITE = "Game is already a favourite."
MSG_NOT_FAVOURITE = "Game is not marked as a favourite."
ERR_INVALID_FAVOURITE_OPTION = "Error: Invalid favourite option."

# FR-10: Search and filter games
MSG_NO_MATCHING_GAMES = "No games match the selected criteria."
ERR_NO_SEARCH_CRITERIA = "Error: At least one search criterion must be provided."
ERR_MIN_RATING_RANGE = (
    "Error: Minimum rating must be an integer between 1 and 10."
)
ERR_INVALID_FAVOURITE_FILTER = "Error: Invalid favourite filter."

# FR-11: List and sort games
MSG_LIBRARY_EMPTY = "The library is empty."
ERR_INVALID_SORT_OPTION = "Error: Invalid sorting option."

# FR-12: Display library statistics
MSG_LIBRARY_EMPTY_STATS = "The library is empty. No statistics available."
MSG_AVERAGE_RATING_NA = "Average rating: N/A"
MSG_MOST_PLAYED_NA = "Most played game: N/A"

# FR-14: Data persistence
MSG_LIBRARY_LOADED = "Library loaded successfully."
MSG_NO_SAVED_LIBRARY = "No saved library found. Starting with an empty library."
ERR_UNABLE_TO_LOAD = "Error: Unable to load library data."
ERR_SAVED_DATA_INVALID = "Error: Saved library data is invalid."
ERR_UNABLE_TO_SAVE = "Error: Unable to save library data. Changes were not applied."
