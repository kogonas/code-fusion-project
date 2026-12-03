USE campus_study_finder;


CREATE TABLE IF NOT EXISTS study_spaces (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    location VARCHAR(255) NOT NULL,
    kind VARCHAR(100) NOT NULL,

    wifi BOOLEAN NOT NULL DEFAULT FALSE,
    outlets BOOLEAN NOT NULL DEFAULT FALSE,
    quiet BOOLEAN NOT NULL DEFAULT FALSE,
    `groups` BOOLEAN NOT NULL DEFAULT FALSE,
    food BOOLEAN NOT NULL DEFAULT FALSE,
    reserve BOOLEAN NOT NULL DEFAULT FALSE,
    offcampus BOOLEAN NOT NULL DEFAULT FALSE,

    noise VARCHAR(255),
    seating VARCHAR(255),
    hours VARCHAR(255),
    eats VARCHAR(500),
    blurb VARCHAR(1000),
    site VARCHAR(500),

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


CREATE TABLE IF NOT EXISTS reviews (
    id INT AUTO_INCREMENT PRIMARY KEY,
    space_id INT NOT NULL,
    user_id INT NOT NULL,
    author VARCHAR(120) NOT NULL,
    rating INT NOT NULL,
    text VARCHAR(2000) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT review_rating_range
        CHECK (rating BETWEEN 1 AND 5),

    FOREIGN KEY (space_id)
        REFERENCES study_spaces(id)
        ON DELETE CASCADE,

    FOREIGN KEY (user_id)
        REFERENCES users(id)
        ON DELETE CASCADE
);


CREATE TABLE IF NOT EXISTS reports (
    id INT AUTO_INCREMENT PRIMARY KEY,
    review_id INT NOT NULL,
    reporter_id INT NOT NULL,
    reason VARCHAR(500) NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'open',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    UNIQUE KEY unique_review_reporter (
        review_id,
        reporter_id
    ),

    FOREIGN KEY (review_id)
        REFERENCES reviews(id)
        ON DELETE CASCADE,

    FOREIGN KEY (reporter_id)
        REFERENCES users(id)
        ON DELETE CASCADE
);


CREATE TABLE IF NOT EXISTS suspended_users (
    user_id INT PRIMARY KEY,
    reason VARCHAR(500) NOT NULL,
    suspended_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id)
        REFERENCES users(id)
        ON DELETE CASCADE
);