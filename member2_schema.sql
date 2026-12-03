USE campus_study_finder;


CREATE TABLE IF NOT EXISTS study_groups (
    id INT AUTO_INCREMENT PRIMARY KEY,
    creator_id INT NOT NULL,
    name VARCHAR(150) NOT NULL,
    course_code VARCHAR(30) NOT NULL,
    description VARCHAR(1000),
    study_style VARCHAR(30) NOT NULL,
    meeting_format VARCHAR(30) NOT NULL,
    preferred_group_size VARCHAR(30) NOT NULL,
    max_capacity INT NOT NULL DEFAULT 5,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT study_group_capacity_range
        CHECK (max_capacity BETWEEN 2 AND 50),

    FOREIGN KEY (creator_id)
        REFERENCES users(id)
        ON DELETE CASCADE
);


CREATE TABLE IF NOT EXISTS group_members (
    id INT AUTO_INCREMENT PRIMARY KEY,
    group_id INT NOT NULL,
    user_id INT NOT NULL,
    joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    UNIQUE KEY unique_group_member (
        group_id,
        user_id
    ),

    FOREIGN KEY (group_id)
        REFERENCES study_groups(id)
        ON DELETE CASCADE,

    FOREIGN KEY (user_id)
        REFERENCES users(id)
        ON DELETE CASCADE
);


CREATE TABLE IF NOT EXISTS group_availability (
    id INT AUTO_INCREMENT PRIMARY KEY,
    group_id INT NOT NULL,
    availability_text VARCHAR(100) NOT NULL,

    UNIQUE KEY unique_group_availability (
        group_id,
        availability_text
    ),

    FOREIGN KEY (group_id)
        REFERENCES study_groups(id)
        ON DELETE CASCADE
);


CREATE TABLE IF NOT EXISTS recommendation_responses (
    id INT AUTO_INCREMENT PRIMARY KEY,
    group_id INT NOT NULL,
    user_id INT NOT NULL,
    response VARCHAR(20) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP
        DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    UNIQUE KEY unique_recommendation_response (
        group_id,
        user_id
    ),

    CONSTRAINT recommendation_response_options
        CHECK (response IN ('Interested', 'Pass')),

    FOREIGN KEY (group_id)
        REFERENCES study_groups(id)
        ON DELETE CASCADE,

    FOREIGN KEY (user_id)
        REFERENCES users(id)
        ON DELETE CASCADE
);