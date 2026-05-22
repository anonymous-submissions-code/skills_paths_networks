import logging

uni_cut_points = {
    "psu": {"number_cutoff": 10, "nums_to_look_at": 1},
    "gmu": {"number_cutoff": 4, "nums_to_look_at": 1},
    "csu": {"number_cutoff": 4, "nums_to_look_at": 1},
    "odu_course_catalog": {"number_cutoff": 4, "nums_to_look_at": 1},
    "ou": {"number_cutoff": 49, "nums_to_look_at": 2},
    "unc": {"number_cutoff": 4, "nums_to_look_at": 1},
    "temple": {"number_cutoff": 49, "nums_to_look_at": 2},
    "sdsu": {"number_cutoff": 4, "nums_to_look_at": 1},
    "purdue": {"number_cutoff": 4, "nums_to_look_at": 1},
    "utsa": {"number_cutoff": 10, "nums_to_look_at": 1},
    "cuny": {"number_cutoff": 4, "nums_to_look_at": 1},
}


def determine_to_keep_course(school: str, course: str) -> bool:
    """Each university has their own rules for what is undergraduate and
    what is not. This function applies those rules to each course
    regardless of university

    Args:
        school (str): school
        course (str): course name

    Returns:
        bool: True if you want to include, False otherwise
    """

    nums_to_look_at = uni_cut_points[school]["nums_to_look_at"]
    number_cutoff = uni_cut_points[school]["number_cutoff"]

    # added for multiple '_' in course names
    course_split = course.split("_")
    if len(course_split) == 2:
        c = course_split[1]
    elif len(course_split) == 3:
        c = course_split[2]
    elif len(course_split) == 4:
        c = course_split[3]
    else:
        logging.info("something went wrong {}-{}".format(school, course))
        return False
    # Used to ignore seminar courses at UNC
    if school.lower() == "unc":
        try:
            if int(c) in range(50, 90):
                return False
        except:
            pass

    # CUNY has some courses that do not have credit hours
    if school.lower() == "cuny":
        try:
            int(c[0:2])
        except:
            return False

    # Purdue has some courses that start with A
    if school.lower() == "purdue":
        if c.startswith("A") or c.startswith("I"):
            if int(c[1 : nums_to_look_at + 1]) <= number_cutoff:
                return True

    # OU has some courses that start with G
    if school.lower() == "ou":
        if c.startswith("G"):
            if int(c[1 : nums_to_look_at + 1]) <= number_cutoff:
                return True

    # PSU has courses with only letters that should be ignored
    if school.lower() == "psu":
        if not any(char.isdigit() for char in c):
            return False

    # Rule for Temple
    if school.lower() == "temple":
        # JD
        if course_split[0] == "JUDO":
            return False
        if (
            c.startswith("D0")
            or c.startswith("A0")
            or c.startswith("A4")
            or c.startswith("I4")
            or c.startswith("T")
            or c.startswith("U")
            or c.startswith("W")
            or c.startswith("F")
        ):
            return False
        # for medical courses
        if (
            c.startswith("M")
            or c.startswith("P")
            or c.startswith("D")
            or c.startswith("A")
            or c.startswith("C")
            or c.startswith("I")
            or c.startswith("J")
            or c.startswith("R")
            or c.startswith("G")
        ):
            if int(c[1 : nums_to_look_at + 1]) <= number_cutoff:
                return True
            else:
                return False

    if int(c[0:nums_to_look_at]) <= number_cutoff:
        return True

    return False
