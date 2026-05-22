import requests, logging, re
from bs4 import BeautifulSoup

# packages for CUNY
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)


def find_prereq(data, value: str) -> list:
    """There are two types 'Recommended Prerequisite' and 'Required Prerequisite'

    Args:
        data (_type_): html
        value (str): course type you are looking for

    Returns:
        list: list of html strings
    """

    include = True
    course_prerequisites_list = []

    for c in data:
        text = c.get_text(strip=True)
        if "Grading" in text:
            if include == True:
                course_prerequisites_list.append(None)
            include = True

        if value in text:
            course_prerequisites_list.append(c)
            include = False

    return course_prerequisites_list


def make_course_title(content) -> str:
    """Used to make a course title by replacing html white space with _

    Args:
        content (_type_): html

    Returns:
        str: cleaned course name
    """
    return content.get_text().split(":")[0].replace("\xa0", "_")


def update_prereq_tags(data: list) -> list:
    """Updates courses as some have numbers only but looking at prior prefixes

    Args:
        data (list): list of courses

    Returns:
        list: cleaned list of course names
    """

    return_list = []
    current_prefix = ""

    for item in data:
        if "_" in item:  # If the item contains a prefix
            current_prefix = item.split("_")[0]
            return_list.append(item)
        else:  # If the item lacks a prefix, add the current prefix
            return_list.append(f"{current_prefix}_{item}")

    return return_list


def find_prereq_by_tags(data) -> list:
    """Finds courses by looking at bubble tags

    Args:
        data (_type_): html data

    Returns:
        list: list of courses with duplicates removed
    """

    if data:

        soup = BeautifulSoup(str(data), "html.parser")
        courses = [a.get_text() for a in soup.find_all("a", class_="bubblelink code")]
        cleaned_courses = [c.replace("\xa0", "_") for c in courses]
        return list(set(update_prereq_tags(cleaned_courses)))

    return None


def build_course_dict(soup: BeautifulSoup) -> dict:
    """Builds the course dictionary for the catalogs

    Args:
        soup (BeautifulSoup): html

    Returns:
        dict: dictionary of courses with requirements and descriptions
    """

    return_dict = {}

    course_titles = soup.find_all("div", class_="courseblocktitle")
    course_descriptions = soup.find_all("div", class_="courseblockdesc")
    course_extra = soup.find_all("div", class_="courseblockextra")
    recommended_prerequisites = find_prereq(course_extra, "Recommended Prerequisite")
    required_prerequisites = find_prereq(course_extra, "Required Prerequisite")

    recommended_prerequisites = [
        find_prereq_by_tags(rp) for rp in recommended_prerequisites
    ]
    required_prerequisites = [find_prereq_by_tags(rp) for rp in required_prerequisites]

    for idx, course in enumerate(course_titles):
        course_title = make_course_title(course)

        return_dict[course_title] = {
            "description": course_descriptions[idx].get_text().replace("\xa0", " "),
            "recommended_prereq": recommended_prerequisites[idx],
            "required_prereq": required_prerequisites[idx],
        }

    return return_dict


def get_gmu_catalog() -> dict:
    """Gets links to each gmu course catalog

    Returns:
        dict: dictionary of degrees with html references
    """
    catalog_url = "https://catalog.gmu.edu/courses/"
    response = requests.get(catalog_url)

    soup = BeautifulSoup(response.text, "html.parser")
    course_catalog = {}

    for course in soup.select("ul.nav.levelone a"):
        href = course.get("href", "").strip()
        text = course.get_text(strip=True).lower().split(" (")[0].replace(" ", "_")
        course_catalog[text] = "https://catalog.gmu.edu/" + href

    return course_catalog


def parse_gmu_catalog(course_catalog: dict) -> dict:
    """Parses GMU's course catalog

    Args:
        course_catalog (dict): catalog with URLs to each discipline

    Returns:
        dict: dictionary of all courses with requirements by discipline
    """

    courses = {}

    for degree_name, url in course_catalog.items():
        print(degree_name)
        response = requests.get(url)
        soup = BeautifulSoup(response.text, "html.parser")
        courses[degree_name] = build_course_dict(soup)

    return courses


#### For ODU ####


def get_catalog(catalog_url: str, base_url: str, select_str: str) -> dict:
    """Gets links to each gmu course catalog

    Returns:
        dict: dictionary of degrees with html references
    """

    response = requests.get(catalog_url)

    soup = BeautifulSoup(response.text, "html.parser")
    course_catalog = {}

    for course in soup.select(select_str):
        href = course.get("href", "").strip()
        text = course.get_text(strip=True).lower().split(" (")[0].replace(" ", "_")
        course_catalog[text] = base_url + href

    return course_catalog


def clean_course_title(course: str) -> str:
    """Used for ODU course titles

    Args:
        course (str): course title

    Returns:
        str: cleaned course title
    """
    course = course.replace(" ", "_")
    course = course.replace("\xa0", "_")
    return course


def get_odu_prereqs(block: BeautifulSoup) -> list:

    pre_coreq = []
    pre_req = []

    pre_coreq_data = block.find_all(
        "span", class_="text detail-precoreq margin--default"
    )
    for pc in pre_coreq_data:
        temp = [i.get_text() for i in pc.find_all("a", class_="bubblelink code")]
        pre_coreq.extend(temp)

    pre_req_data = block.find_all("span", class_="text detail-prereq margin--default")
    for pc in pre_req_data:
        temp = [i.get_text() for i in pc.find_all("a", class_="bubblelink code")]
        pre_req.extend(temp)

    pq = [clean_course_title(i) for i in pre_coreq + pre_req]

    return pq


def clean_odu_course_description(text: str) -> str:
    """Used to clean the course description on ODU's webpage.

    Args:
        text (str): course description

    Returns:
        str: cleaned string
    """
    text = re.sub(r"([a-z.,!?])([A-Z]+)\xa0", r"\1 \2 ", text)
    text = text.replace("\xa0", " ")
    return text


def odu_create_department_course_dict(soup: BeautifulSoup) -> dict:
    """Used to make a dictionary for each department

    Args:
        soup (BeautifulSoup): the departments website

    Returns:
        dict: {course:{information},...}
    """
    course_data = {}
    course_blocks = soup.find_all("div", class_="courseblock")

    for block in course_blocks:

        course_title = block.find(
            "span", class_="text detail-xrefcode margin--tiny text--semibold text--big"
        ).get_text(strip=True)

        course_title = clean_course_title(course_title)
        try:
            description = block.find("p", class_="courseblockextra noindent").get_text(
                strip=True
            )

            string_description = clean_odu_course_description(description)

            prerequisites = get_odu_prereqs(block)

            # Append to course data
            course_data[course_title] = {
                "description": string_description,
                "prerequisites": prerequisites,
            }
        except:
            logging.info("Failed to grab {}".format(course_title))
    return course_data


def build_odu_catalog(odu_catalog: dict) -> dict:
    """iterates through the departments and urls and then stores them

    Args:
        odu_catalog (dict): {department:url}

    Returns:
        dict: course catalog
    """
    odu_course_catalog = {}
    for department, url in odu_catalog.items():
        try:
            d_name = (
                department.split("_-_")[1]
                .replace("-", "_")
                .replace("_&_", "_")
                .replace("'s", "")
            )
        except:
            d_name = (
                department.split("_–_")[1]
                .replace("-", "_")
                .replace(",", "")
                .replace("_&_", "_")
                .replace("'s", "")
            )

        response = requests.get(url)
        soup = BeautifulSoup(response.text)
        odu_course_catalog[d_name] = odu_create_department_course_dict(soup)
    return odu_course_catalog


### For OK ###


def get_ok_catalog(url: str = "https://ou-public.courseleaf.com/courses/") -> dict:
    """Grabs OK universities course catalog

    Args:
        url (str, optional): url. Defaults to 'https://ou-public.courseleaf.com/courses/'.

    Returns:
        dict: {department:url,...}
    """
    catalog_dict = {}
    response = requests.get(url)
    soup = BeautifulSoup(response.text, "html.parser")
    sections = soup.find_all("ul")
    links = soup.find_all("a", sections[6])
    for l in links[58:270]:
        d_name = (
            l.get_text()
            .split("-")[1]
            .replace(",", "")
            .replace(" & ", "_")
            .replace(" ", "_")
            .replace("__", "_")
            .lower()
        )
        catalog_dict[d_name] = (
            "https://ou-public.courseleaf.com" + l.get("href", "").strip()
        )
    return catalog_dict


def clean_full_course_2(text: str) -> str:
    """Used to clean course names

    Args:
        text (str): name to clean

    Returns:
        str: cleaned name
    """
    pattern = r"([A-Z]{4})([0-9]{4})"
    replacement = r"\1_\2"
    result = re.sub(pattern, replacement, text)
    return result


def ou_determine_partial(all: list, partial: list) -> list:
    keep_list = []
    for p in partial:
        keep = True
        for a in all:
            if p in a:
                keep = False
                break
        if keep:
            keep_list.append(p)
    return keep_list


def ou_determine_course_description(text: str) -> str:
    """Looks at OU course description and returns a cleaned version of it.

    Args:
        text (str): description text

    Returns:
        str: cleaned description
    """
    description = ""
    for idx, i in enumerate(text.split(".")):
        if all(
            x not in i
            for x in (
                "Prerequisite",
                "Prerequisites",
                "Corequisite",
                "Corequisites",
                "May be repeated",
                "Course Fee",
                "Differential Tuition",
                "Generally offered",
            )
        ):
            if idx == 0:
                description = i
            else:
                description = description + ". " + i

    sentences = re.split(r"(?<=\.) ", description)
    sentences[0] = sentences[0].replace(".", "")
    result = " ".join(sentences)
    return result.lstrip()


def find_ok_course_search_matches(search: re.search, code: str) -> list:
    """Finds the matches for prereqs and coreqs

    Args:
        search (re.search): search results
        code (str): department code

    Returns:
        list: deduped list
    """
    pattern_all_course = r"([A-Z]{4}\xa0[0-9]{4})"
    pattern_all_course_2 = r"([A-Z]{4}[0-9]{4})"
    pattern_partial_course = r"[0-9]{4}"

    all_partial = []
    all_complete = []
    all_complete_2 = []

    for group in search.groups():
        if group:
            matches_partial_course = re.findall(pattern_partial_course, group)
            matches_partial_course_2 = re.findall(pattern_all_course_2, group)
            matches_all_course = re.findall(pattern_all_course, group)
            all_partial.extend(matches_partial_course)
            all_complete.extend(matches_all_course)
            all_complete_2.extend(matches_partial_course_2)

    cleaned_all = [i.replace("\xa0", "_") for i in all_complete]
    cleaned_all_2 = [clean_full_course_2(i) for i in all_complete_2]
    keep_partial = ou_determine_partial(cleaned_all + cleaned_all_2, all_partial)
    cleaned_partial = [code + "_" + i for i in keep_partial]

    return list(set(cleaned_all + cleaned_partial + cleaned_all_2))


def find_ok_prerequisites(text: str, code: str) -> list:
    """Creates a list of prereqs

    Args:
        text (str): description block text
        code (str): code of department

    Returns:
        list: List of prereqs
    """
    results = []
    # search = re.search(r"Prerequisite: (.*?);|Prerequisite: (.*?)[\.\n]", text)
    search = re.search(
        r"Prerequisite: (.*?)\.|Prerequisite: (.*?);|Prerequisite: (.*?)[\.\n]", text
    )
    if search:
        results.extend(find_ok_course_search_matches(search, code))
    search = re.search(
        r"Prerequisites: (.*?)\.|Prerequisites: (.*?);|Prerequisites: (.*?)[\.\n]", text
    )
    if search:
        results.extend(find_ok_course_search_matches(search, code))
    search = re.search(
        r"Corequisite: (.*?)\.|Corequisite: (.*?);|Corequisite: (.*?)[\.\n]", text
    )
    if search:
        results.extend(find_ok_course_search_matches(search, code))
    search = re.search(
        r"Corequisites: (.*?)\.|Corequisites: (.*?);|Corequisites: (.*?)[\.\n]", text
    )
    if search:
        results.extend(find_ok_course_search_matches(search, code))

    return list(set(results))


def build_ok_department_catalog(
    soup: BeautifulSoup,
    title_tag: str = "courseblocktitle noindent",
    desc_tag: str = "courseblockdesc",
) -> dict:
    """Creates ok course catalog for a department

    Args:
        soup (BeautifulSoup): soup for department website

    Returns:
        dict: {course:{prerequisites:list,description:str},...}
    """

    course_dict = {}

    title_soup = soup.find_all("p", class_=title_tag)
    titles = [
        title.get_text().split(".")[0].replace(" ", "").replace("\xa0", "_")
        for title in title_soup
    ]

    description_soup = soup.find_all("p", class_=desc_tag)
    descriptions = [d.get_text() for d in description_soup]

    if len(titles) != len(descriptions):
        raise

    for idx, course in enumerate(titles):
        course_dict[course] = {
            "prerequisites": find_ok_prerequisites(
                descriptions[idx], course.split("_")[0]
            ),
            "description": ou_determine_course_description(descriptions[idx]),
        }

    return course_dict


def build_ok_course_catalog(catalog: dict) -> dict:
    """Creates the course catalog for OU

    Args:
        catalog (dict): OU's department catalog

    Returns:
        dict: OUs course catalog
    """

    ok_course_catalog = {}
    for dept, url in catalog.items():
        course_text = requests.get(url)
        soup = BeautifulSoup(course_text.text, "html.parser")
        try:
            ok_course_catalog[dept] = build_ok_department_catalog(soup)
        except:
            print(dept)

    return ok_course_catalog


#### UTSA


def utsa_determine_course_description(text: str) -> str:
    """Looks at OU course description and returns a cleaned version of it.

    Args:
        text (str): description text

    Returns:
        str: cleaned description
    """
    description = ""
    for idx, i in enumerate(text.split(".")):
        if all(
            x not in i
            for x in (
                "Prerequisite",
                "Prerequisites",
                "Corequisite",
                "Corequisites",
                "May be repeated",
                "Course Fee",
                "Course Fee:",
                "Course Fees",
                "Course Fees:",
                "Differential Tuition",
                "Generally offered",
                "Credit can be earned for only",
                "Credit cannot be earned for both",
                "courses are considered to be equivalent",
                "20;",
                "STSI $21",
                ".60;",
                "DL01 $75",
                "May apply toward the Core Curriculum requirement",
                "60",
                "STLF",
                "LRLF",
                "$6",
                "27;",
            )
        ):
            if idx == 0:
                description = i
            else:
                description = description + ". " + i

    sentences = re.split(r"(?<=\.) ", description)
    sentences[0] = sentences[0].replace(".", "")
    result = " ".join(sentences)
    return result.lstrip()


def find_utsa_course_search_matches(
    search: re.search, code: str, exclude_criteria: str = "not enroll"
) -> list:
    """Finds the matches for prereqs and coreqs

    Args:
        search (re.search): search results
        code (str): department code
        exclude_criteria(str, optional): using to see if this changes the outcome

    Returns:
        list: deduped list
    """
    pattern_all_course = r"([A-Z]{3}\xa0[0-9]{4})"
    pattern_all_course_2 = r"([A-Z]{3}[0-9]{4})"
    pattern_partial_course = r"[0-9]{4}"

    all_partial = []
    all_complete = []
    all_complete_2 = []

    for group in search.groups():
        if group:
            if exclude_criteria in group:
                continue
            matches_partial_course = re.findall(pattern_partial_course, group)
            matches_partial_course_2 = re.findall(pattern_all_course_2, group)
            matches_all_course = re.findall(pattern_all_course, group)
            all_partial.extend(matches_partial_course)
            all_complete.extend(matches_all_course)
            all_complete_2.extend(matches_partial_course_2)

    cleaned_all = [i.replace("\xa0", "_") for i in all_complete]
    cleaned_all_2 = [clean_full_course_2(i) for i in all_complete_2]
    keep_partial = ou_determine_partial(cleaned_all + cleaned_all_2, all_partial)
    cleaned_partial = [code + "_" + i for i in keep_partial]

    return list(set(cleaned_all + cleaned_partial + cleaned_all_2))


def find_utsa_prerequisites(text: str, code: str) -> list:
    """Creates a list of prereqs

    Args:
        text (str): description block text
        code (str): code of department

    Returns:
        list: List of prereqs
    """
    results = []
    # search = re.search(r"Prerequisite: (.*?);|Prerequisite: (.*?)[\.\n]", text)
    search = re.search(
        r"Prerequisite: (.*?)\.|Prerequisite: (.*?);|Prerequisite: (.*?)[\.\n]", text
    )
    if search:
        results.extend(find_utsa_course_search_matches(search, code))
    search = re.search(
        r"Prerequisites: (.*?)\.|Prerequisites: (.*?);|Prerequisites: (.*?)[\.\n]", text
    )
    if search:
        results.extend(find_utsa_course_search_matches(search, code))
    search = re.search(
        r"Corequisite: (.*?)\.|Corequisite: (.*?);|Corequisite: (.*?)[\.\n]", text
    )
    if search:
        results.extend(find_utsa_course_search_matches(search, code))
    search = re.search(
        r"Corequisites: (.*?)\.|Corequisites: (.*?);|Corequisites: (.*?)[\.\n]", text
    )
    if search:
        results.extend(find_utsa_course_search_matches(search, code))

    return list(set(results))


def build_utsa_department_catalog(
    soup: BeautifulSoup,
    title_tag: str = "courseblocktitle",
    desc_tag: str = "courseblockdesc",
) -> dict:
    """Creates ok course catalog for a department

    Args:
        soup (BeautifulSoup): soup for department website

    Returns:
        dict: {course:{prerequisites:list,description:str},...}
    """

    course_dict = {}

    title_soup = soup.find_all("p", class_=title_tag)
    titles = [
        title.get_text().split(".")[0].replace(" ", "").replace("\xa0", "_")
        for title in title_soup
    ]

    description_soup = soup.find_all("p", class_=desc_tag)
    descriptions = [d.get_text() for d in description_soup]

    if len(titles) != len(descriptions):
        raise

    for idx, course in enumerate(titles):
        course_dict[course] = {
            "prerequisites": find_utsa_prerequisites(
                descriptions[idx], course.split("_")[0]
            ),
            "description": utsa_determine_course_description(descriptions[idx]),
        }

    return course_dict


def build_utsa_course_catalog(catalog: dict) -> dict:
    """Creates the course catalog for UTSA

    Args:
        catalog (dict): UTSA's department catalog

    Returns:
        dict: UTSA's course catalog
    """
    utsa_course_catalog = {}
    for dept, url in catalog.items():
        try:
            course_text = requests.get(url)
            soup = BeautifulSoup(course_text.text, "html.parser")
            utsa_course_catalog[dept] = build_utsa_department_catalog(
                soup, title_tag="courseblocktitle"
            )
        except:
            print(dept)

    return utsa_course_catalog


def get_utsa_catalog(
    url: str = "https://catalog.utsa.edu/undergraduate/azindex/",
) -> dict:
    """Grabs utsa universities course catalog

    Args:
        url (str, optional): url. Defaults to 'https://catalog.utsa.edu/undergraduate/azindex/'.

    Returns:
        dict: {department:url,...}
    """
    catalog_dict = {}
    response = requests.get(url)
    soup = BeautifulSoup(response.text, "html.parser")

    links = soup.find_all("a")

    for l in links[126:345]:
        if len(l.get_text()) <= 1:
            continue
        d_name = l.get_text().replace(" ", "_").replace("'s", "").lower().split("_(")[0]
        catalog_dict[d_name] = "https://catalog.utsa.edu" + l.get("href", "").strip()

    return catalog_dict


#### Temple
def get_temple_catalog(
    url: str = "https://bulletin.temple.edu/courses/",
) -> dict:
    """Grabs utsa universities course catalog

    Args:
        url (str, optional): url. Defaults to 'https://bulletin.temple.edu/courses/'.

    Returns:
        dict: {department:url,...}
    """
    catalog_dict = {}
    response = requests.get(url)
    soup = BeautifulSoup(response.text, "html.parser")
    sections = soup.find_all("ul")
    links = sections[11].find_all("a")

    for l in links:
        d_name = l.get_text().replace(" ", "_").replace("'s", "").lower().split("_(")[0]
        catalog_dict[d_name] = "https://bulletin.temple.edu" + l.get("href", "").strip()

    return catalog_dict


def temple_find_any(text: str, code: str) -> list:
    """Handles the issue that temple has with the "ANY"

    Args:
        text (str): string to look at
        code (str): course code if not found

    Returns:
        list: list of identified courses
    """
    match = re.search(r"any ([A-Z]{4}) course numbered (\d{4})(?: to (\d{4}))?", text)

    results = []

    if match:
        course = match.group(1)  # Extract course code
        start_number = match.group(2)  # Extract the first number
        end_number = match.group(3)  # Extract the second number (if exists)

        # Add the first number to the results
        results.append(f"{course}_{start_number}")

        # If there's a range, add the second number
        if end_number:
            results.append(f"{course}_{end_number}")
        return results

    # If no course range, check for a standalone 4-digit number
    standalone_match = re.search(r"\b(\d{4})\b", text)
    if standalone_match:
        number = standalone_match.group(1)
        results.append("{}_{}".format(code, number))

    return results


def temple_find_all_pre_reqs(pre_reqs: BeautifulSoup, code: str) -> list:
    """Used to identify pre-reqs at temple

    Args:
        pre_reqs (BeautifulSoup): _description_
        code (str): _description_

    Returns:
        list: _description_
    """
    pattern_1 = r"([A-Z]{3,4}\xa0[0-9]{3,4})"
    pattern_2 = r"([A-Z]{3,4}[0-9]{3,4})"
    pattern_2a = r"([A-Z]{3,4} [0-9]{3,4})"
    pattern_3 = r"[0-9]{3,4}"
    linked_pq = [pq.get_text().replace("\xa0", "_") for pq in pre_reqs.find_all("a")]
    text = pre_reqs.get_text()
    first_list = [pq.replace("\xa0", "_") for pq in re.findall(pattern_1, text)]
    second_list = [pq for pq in re.findall(pattern_2, text)]
    second_list_a = [pq.replace(" ", "_") for pq in re.findall(pattern_2a, text)]
    third_list = temple_find_any(text, code)

    agg_list = linked_pq + first_list + second_list + second_list_a + third_list
    partial_list = [pq for pq in re.findall(pattern_3, text)]
    keep_partial = ou_determine_partial(agg_list, partial_list)
    cleaned_partial = [code + "_" + i for i in keep_partial]

    all = agg_list + cleaned_partial

    return list(set(all))


def build_temple_department_catalog(soup: BeautifulSoup) -> dict:
    course_dict = {}
    course_descriptions = soup.find_all("div", class_="sc_sccoursedescs")
    course_blocks = course_descriptions[0].find_all("div", class_="courseblock")
    for course in course_blocks:
        course_description = course.find("div", class_="courseblockheaddiv").get_text()
        # course_information = course.find_all('p')
        course_title = (
            course.find("p", class_="courseblocktitle")
            .get_text()
            .split(".")[0]
            .replace("\xa0", "_")
            .replace(" ", "_")
        )
        pre_reqs = []
        for idx, p in enumerate(course.find_all("p", class_="courseblockpart")):
            if "Pre-requisite" in p.get_text():
                pre_reqs = temple_find_all_pre_reqs(p, course_title.split("_")[0])
                break

        course_dict[course_title] = {
            "description": course_description,
            "prerequisites": pre_reqs,
        }
    return course_dict


def build_temple_course_catalog(catalog: dict) -> dict:
    """Creates the course catalog for temple

    Args:
        catalog (dict): temple's department catalog

    Returns:
        dict: temple's course catalog
    """
    course_catalog = {}
    for dept, url in catalog.items():
        try:
            course_text = requests.get(url)
            soup = BeautifulSoup(course_text.text, "html.parser")
            course_catalog[dept] = build_temple_department_catalog(soup)
        except:
            print(dept)

    return course_catalog


### PSU
def add_underscore(strings: list) -> list:
    """Used to add underscores if not present

    Args:
        strings (list): list of pre_reqs

    Returns:
        list: cleaned list of prereqs
    """
    return [re.sub(r"([A-Z]{2,4})(?=[0-9]{1,4})", r"\1_", s) for s in strings]


def determine_psu_pre_reqs(cb) -> list:
    """Finds the pre_reqs for PSU

    Args:
        cb (function): The block that has the pre-req

    Returns:
        list: list of pre-reqs
    """
    pre_reqs = [
        pq.get_text().replace("\xa0", "_") for pq in cb.find_all("a") if len(pq) > 2
    ]

    text = cb.get_text()
    pattern = r"([A-Z]{2,5}[\xa0 ]?[0-9]{1,4})"
    pre_reqs_2 = [
        pq.replace(" ", "_").replace("\xa0", "_") for pq in re.findall(pattern, text)
    ]

    pqs = pre_reqs + pre_reqs_2
    final_pqs = []
    for p in pqs:
        if p not in final_pqs:
            final_pqs.append(p)
    return add_underscore(final_pqs)


def get_psu_catalog(
    url: str = "https://bulletins.psu.edu/university-course-descriptions/undergraduate/",
) -> dict:
    """Grabs psu universities course catalog

    Args:
        url (str, optional): url. Defaults to 'https://bulletins.psu.edu/university-course-descriptions/undergraduate/'.

    Returns:
        dict: {department:url,...}
    """
    catalog_dict = {}
    response = requests.get(url)
    soup = BeautifulSoup(response.text, "html.parser")
    sections = soup.find_all("ul")
    for sect in sections[7:30]:
        links = sect.find_all("a")

        for l in links:
            d_name = (
                l.get_text().replace(" ", "_").replace("'s", "").lower().split("_(")[0]
            )
            catalog_dict[d_name] = (
                "https://bulletins.psu.edu" + l.get("href", "").strip()
            )

    return catalog_dict


def build_psu_department_catalog(soup: BeautifulSoup) -> dict:
    """Builds the department catalog for PSU

    Args:
        soup (BeautifulSoup): department website

    Returns:
        dict: {course:{description:str,prerequisites:[]}}
    """
    course_dict = {}
    blocks = soup.find_all("div", class_="courseblock")
    for block in blocks:
        course_title = (
            block.find("div", class_="course_codetitle")
            .get_text()
            .split(":")[0]
            .replace(" ", "_")
        )
        try:
            course_description = (
                block.find("div", class_="courseblockdesc").get_text().replace("\t", "")
            )
            pre_reqs = []
            for cb in block.find_all("div", class_="courseblockextra"):
                if "Prerequisite" in cb.get_text():
                    pre_reqs = determine_psu_pre_reqs(cb)

            course_dict[course_title] = {
                "description": course_description,
                "prerequisites": pre_reqs,
            }
        except:
            print(course_title)
    return course_dict


def build_psu_course_catalog(catalog: dict) -> dict:
    """Creates the course catalog for PSU

    Args:
        catalog (dict): PSU's department catalog

    Returns:
        dict: PSU's course catalog
    """
    course_catalog = {}
    for dept, url in catalog.items():
        try:
            course_text = requests.get(url)
            soup = BeautifulSoup(course_text.text, "html.parser")
            course_catalog[dept] = build_psu_department_catalog(soup)
        except:
            print(dept)

    return course_catalog


### UNC
def get_unc_catalog(
    url: str = "https://catalog.unc.edu/courses/",
) -> dict:
    """Grabs unc universities course catalog

    Args:
        url (str, optional): url. Defaults to 'https://catalog.unc.edu/courses/'.

    Returns:
        dict: {department:url,...}
    """
    catalog_dict = {}
    response = requests.get(url)
    soup = BeautifulSoup(response.text, "html.parser")
    links = soup.find_all("div", id="atozindex")[0].find_all("a")
    for link in links:
        url = link.get("href", "").strip()
        if len(url) > 0:
            d_name = link.get_text().strip().lower().split(" (")[0].replace(" ", "_")
            catalog_dict[d_name] = "https://catalog.unc.edu" + url
    return catalog_dict


def unc_find_all_pre_reqs(pre_reqs: BeautifulSoup, code: str) -> list:
    """Used to identify pre-reqs at temple

    Args:
        pre_reqs (BeautifulSoup): _description_
        code (str): _description_

    Returns:
        list: _description_
    """
    pattern_1 = r"([A-Z]{3,4}\xa0[0-9]{3,4})"
    pattern_2 = r"([A-Z]{3,4}[0-9]{3,4})"
    pattern_2a = r"([A-Z]{3,4} [0-9]{3,4})"
    # pattern_3 = r"[0-9]{3,4}"
    pattern_3 = r"[0-9]{2,4}[A-Z]?"

    linked_pq = [pq.get_text().replace("\xa0", "_") for pq in pre_reqs.find_all("a")]
    text = pre_reqs.get_text()
    first_list = [pq.replace("\xa0", "_") for pq in re.findall(pattern_1, text)]
    second_list = [pq for pq in re.findall(pattern_2, text)]
    second_list_a = [pq.replace(" ", "_") for pq in re.findall(pattern_2a, text)]
    third_list = temple_find_any(text, code)

    agg_list = linked_pq + first_list + second_list + second_list_a + third_list
    partial_list = [pq for pq in re.findall(pattern_3, text)]

    # used because some hyperlinks are only numbers
    agg_list = list(set(agg_list) - set(partial_list))

    keep_partial = ou_determine_partial(agg_list, partial_list)
    cleaned_partial = [code + "_" + i for i in keep_partial]

    all = agg_list + cleaned_partial

    return list(set(all))


def build_unc_department_catalog(soup: BeautifulSoup) -> dict:
    """Builds the department catalog for UNC

    Args:
        soup (BeautifulSoup): department website

    Returns:
        dict: {course:{description:str,prerequisites:[]}}
    """
    course_dict = {}
    blocks = soup.find_all("div", class_="courseblock")
    for block in blocks:
        course_title = (
            block.find(
                "span", class_="text detail-code margin--tiny text--semibold text--big"
            )
            .get_text()
            .replace(".", "")
            .replace(" ", "_")
        )
        course_descriptions = block.find_all("p", class_="courseblockextra")
        if len(course_descriptions) > 1:
            raise ValueError("description - {}".format(course_title))
        else:
            if len(course_descriptions) == 0:
                course_description == ""
            else:
                course_description = (
                    block.find_all("p", class_="courseblockextra")[0]
                    .get_text()
                    .lstrip()
                )
        pqs = block.find_all("span", class_="text detail-requisites margin--default")
        if len(pqs) > 1:
            raise ValueError("pre-reqs - {}".format(course_title))
        else:
            if len(pqs) == 0:
                pre_reqs = []
            else:
                pre_reqs = unc_find_all_pre_reqs(pqs[0], course_title.split("_")[0])

        course_dict[course_title] = {
            "description": course_description,
            "prerequisites": pre_reqs,
        }

    return course_dict


def build_unc_course_catalog(catalog: dict) -> dict:
    """Creates the course catalog for UNC

    Args:
        catalog (dict): UNC's department catalog

    Returns:
        dict: UNC's course catalog
    """
    course_catalog = {}
    for dept, url in catalog.items():
        try:
            course_text = requests.get(url)
            soup = BeautifulSoup(course_text.text, "html.parser")
            course_catalog[dept] = build_unc_department_catalog(soup)
        except:
            print(dept)

    return course_catalog


#### Colorado State
def get_csu_catalog(
    url: str = "https://catalog.colostate.edu/general-catalog/courses-az/",
) -> dict:
    """Grabs unc universities course catalog

    Args:
        url (str, optional): url. Defaults to 'https://catalog.colostate.edu/general-catalog/courses-az/'.

    Returns:
        dict: {department:url,...}
    """
    catalog_dict = {}
    response = requests.get(url)
    soup = BeautifulSoup(response.text, "html.parser")
    # return soup
    links = soup.find_all("div", id="atozindex")[0].find_all("a")
    for link in links:
        url = link.get("href", "").strip()
        if len(url) > 0:
            d_name = (
                link.get_text()
                .strip()
                .lower()
                .split(" (")[0]
                .split(",")[0]
                .split("-")[0]
                .replace(" + ", "_")
                .replace("/", "_")
                .replace(" ", "_")
                .replace("'", "")
            )
            catalog_dict[d_name] = "https://catalog.colostate.edu" + url
    return catalog_dict


def parse_csu_pre_req(text: str) -> list:
    """Used to parse prerequistes for Colorado State

    Args:
        text (str): text

    Returns:
        list: links found in text
    """
    prs = []
    soup = BeautifulSoup(text, "html.parser")
    links = soup.find_all("a")
    for link in links:
        code = link.get_text().replace("\xa0", "_")
        prs.append(code)

    return prs


def build_csu_department_catalog(soup: BeautifulSoup) -> dict:
    """Builds the department catalog for UNC

    Args:
        soup (BeautifulSoup): department website

    Returns:
        dict: {course:{description:str,prerequisites:[]}}
    """
    course_dict = {}
    blocks = soup.find_all("div", class_="courseblock")

    for block in blocks:
        try:
            course_titles = block.find_all("p", class_="courseblocktitle")
            if len(course_titles) > 1:
                raise ValueError("course_title - {}".format(course_titles[0]))
            else:
                course_title = (
                    course_titles[0].get_text().replace("\xa0", "_").split("__")[0]
                )
            desc_block = block.find_all("p", class_="courseblockdesc")
            if len(desc_block) > 1:
                raise ValueError("course_info - {}".format(course_title))
            else:
                split_text = [
                    str(content).strip() for content in desc_block[0] if content != "\n"
                ]
                store_pr = False
                prs = []
                for idx, content in enumerate(split_text):
                    if "Registration" in content:
                        store_pr = False
                    if store_pr:
                        if len(content) > 0:
                            prs.append(content)
                    if "Course Description:" in content:
                        course_description = split_text[idx + 1].replace("<br/>", "")
                    if "Prerequisite:" in content:
                        store_pr = True

            pre_reqs = []
            if len(prs) > 0:
                for pr in prs:
                    pre_reqs.extend(parse_csu_pre_req(pr))

            course_dict[course_title] = {
                "description": course_description,
                "prerequisites": pre_reqs,
            }
        except:
            print(course_title)

    return course_dict


def build_csu_course_catalog(catalog: dict) -> dict:
    """Creates the course catalog for CSU

    Args:
        catalog (dict): CSU's department catalog

    Returns:
        dict: CSU's course catalog
    """
    course_catalog = {}
    for dept, url in catalog.items():
        try:
            course_text = requests.get(url)
            soup = BeautifulSoup(course_text.text, "html.parser")
            course_catalog[dept] = build_csu_department_catalog(soup)
        except:
            print(dept)

    return course_catalog


### SDSU
def get_sdsu_catalog_page(
    page: int,
    base_url: str = "https://catalog.sdsu.edu/search_advanced.php?cur_cat_oid=10&ecpage=1&cpage={}&ppage=1&pcpage=1&spage=1&tpage=1&search_database=Search&filter%5Bkeyword%5D=&filter%5B3%5D=1&filter%5B31%5D=1",
) -> dict:
    """Grabs sdsu universities course page links for a given page

    Args:
        url (str, optional): url. Defaults to 'https://catalog.sdsu.edu/search_advanced.php?cur_cat_oid=10&ecpage=1&cpage=1&ppage=1&pcpage=1&spage=1&tpage=1&search_database=Search&filter%5Bkeyword%5D=&filter%5B3%5D=1&filter%5B31%5D=1'.

    Returns:
        dict: {department:url,...}
    """
    response = requests.get(base_url.format(page))
    soup = BeautifulSoup(response.text, "html.parser")
    table_body = soup.find_all("td", class_="block_content_outer")[0]
    links = table_body.find_all("a")
    urls = []
    stop = 16
    if page == 509:
        stop = 15
    for link in links[6:stop]:
        url = "https://catalog.sdsu.edu/" + link.get("href").strip()
        urls.append(url)

    return urls


def get_sdsu_catalog_urls(page_numbers: int = 509) -> list:
    """Gets all course URLs for the school

    Args:
        page_numbers (int, optional): number of pages. Defaults to 509.

    Returns:
        list: list of class urls
    """
    urls = []
    count = 0
    logging.info("starting urls")
    for page in range(1, page_numbers + 1):
        urls.extend(get_sdsu_catalog_page(page))
        if count % 10 == 0:
            logging.info("url: {}".format(count))

        count += 1
    return urls


def get_sdsu_target_text(strong_tag: BeautifulSoup) -> str:
    """Identifies the target text of interest

    Args:
        strong_tag (BeautifulSoup): tag you will iterate through

    Returns:
        str: string with information you are looking for.
    """
    target_text = ""
    for sibling in strong_tag.next_siblings:
        if sibling.name == "br":  # Stop when encountering <br/><br/>
            break
        target_text += str(sibling)
    return target_text


def find_sdsu_course_info(soup: BeautifulSoup, course_title) -> dict:
    """Takes the content from one of the course websites

    Args:
        soup (BeautifulSoup): _description_

    Returns:
        dict: {
                "description": course_description,
                "prerequisites": pre_reqs,
            }
    """
    strong_tags = soup.find_all("strong")
    if len(strong_tags) > 4:
        course_description = get_sdsu_target_text(strong_tags[4])
    else:
        course_description = get_sdsu_target_text(strong_tags[2])
        logging.info(course_title)
    link_soup = BeautifulSoup(get_sdsu_target_text(strong_tags[3]), "html.parser")
    links = link_soup.find_all("a")
    pre_reqs = []
    for link in links:
        pq = link.get_text().replace(" ", "_")
        if pq != "Graduation_Requirements":
            pre_reqs.append(pq)

    return {
        "description": course_description,
        "prerequisites": pre_reqs,
    }


def build_sdsu_course_catalog(all_urls: list) -> dict:
    """Creates the course catalog for SDSU

    Args:
        catalog (dict): SDSU's department catalog

    Returns:
        dict: SDSU's course catalog
    """
    catalog_dict = {}
    count = 0
    for url in all_urls:
        count += 1
        if count % 100 == 0:
            logging.info("course number: {}".format(count))
        resp = requests.get(url)
        soup = BeautifulSoup(resp.text, "html.parser")
        blocks = soup.find_all("td", class_="block_content")
        if len(blocks) > 1:
            raise ValueError("course_title: {}".format(blocks[0]))
        else:
            course_title = (
                blocks[0]
                .find_all("h1", id="course_preview_title")[0]
                .get_text()
                .split(" - ")[0]
                .replace(" ", "_")
            )

        catalog_dict[course_title] = find_sdsu_course_info(soup)

    return catalog_dict


### Purdue


def get_purdue_catalog_page(
    page: int,
    base_url: str = "https://catalog.purdue.edu/search_advanced.php?cur_cat_oid=17&ecpage=1&cpage={}&ppage=1&pcpage=1&spage=1&tpage=1&search_database=Search&filter%5Bkeyword%5D=&filter%5Bchosen_locations%5D=&filter%5B3%5D=1&filter%5B31%5D=1&filter%5B1%5D=1&filter%5B28%5D=1&filter%5B30%5D=1",
) -> dict:
    """Grabs sdsu universities course page links for a given page

    Args:
        url (str, optional): url. Defaults to 'https://catalog.purdue.edu/search_advanced.php?cur_cat_oid=17&ecpage=1&cpage=1&ppage=1&pcpage=1&spage=1&tpage=1&search_database=Search&filter%5Bkeyword%5D=&filter%5Bchosen_locations%5D=&filter%5B3%5D=1&filter%5B31%5D=1&filter%5B1%5D=1&filter%5B28%5D=1&filter%5B30%5D=1'.

    Returns:
        dict: {department:url,...}
    """
    response = requests.get(base_url.format(page))
    soup = BeautifulSoup(response.text, "html.parser")
    table_body = soup.find_all("td", class_="block_content_outer")[0]
    links = table_body.find_all("a")
    urls = []
    stop = 56
    if page == 176:
        stop = 16
    for idx, link in enumerate(links[6:stop]):
        try:
            url = "https://catalog.purdue.edu/" + link.get("href").strip()
            urls.append(url)
        except:
            print(idx)

    return urls


def get_purdue_catalog_urls(page_numbers: int = 176) -> list:
    """Gets all course URLs for the school

    Args:
        page_numbers (int, optional): number of pages. Defaults to 509.

    Returns:
        list: list of class urls
    """
    urls = []
    for page in range(1, page_numbers + 1):
        urls.extend(get_purdue_catalog_page(page))
    return urls


def clean_purdue_prereqs(pqs: str) -> list:
    """Used to get Purdue's pre-reqs

    Args:
        pqs (str): string with pre-reqs

    Returns:
        list: cleaned list of pre-reqs
    """
    pattern = r"[A-Z]{2,4}\s[0-9]{5}"
    matches = re.findall(pattern, pqs)
    return [m.replace(" ", "_") for m in matches]


### CUNY
def get_cuny_department_urls(
    url: str = "https://hunter-undergraduate.catalog.cuny.edu/courses?page=1",
) -> dict:
    """Gets a full list of department urls

    Args:
        url (str, optional): URL to catalog home age. Defaults to 'https://hunter-undergraduate.catalog.cuny.edu/courses?page=1'.

    Returns:
        dict: {department: url,....}
    """

    # Setup Selenium WebDriver
    options = webdriver.ChromeOptions()
    options.add_argument("--headless")  # Run in headless mode (no UI)
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")

    # Start the WebDriver
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    driver.get(url)
    wait = WebDriverWait(driver, 10)
    elements = wait.until(
        EC.presence_of_all_elements_located(
            (By.CSS_SELECTOR, "#main-content > section > div.flex.flex-wrap.mt-4.-mx-2")
        )
    )

    url_dict = {}
    links = elements[0].find_elements(By.TAG_NAME, "a")  # Get all <a> inside divs
    for link in links:
        url_dict[
            link.get_attribute("text")
            .lower()
            .replace(" ", "_")
            .replace("\n__________", "")
            .replace("\n________", "")
        ] = link.get_attribute("href")

    driver.close()
    return url_dict


def get_cuny_course_urls(url: str) -> dict:
    """Get urls for the courses in a department

    Args:
        url (str): department url

    Returns:
        dict: {course:url,...}
    """

    options = webdriver.ChromeOptions()
    options.add_argument("--headless")  # Run in headless mode (no UI)
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    driver.get(url)
    wait = WebDriverWait(driver, 10)
    try:
        elements = wait.until(
            EC.presence_of_all_elements_located(
                (By.CSS_SELECTOR, ".sticky-cell.bg-white")
            )
        )
    except:
        logging.info("FAILED {}".format(url))
        return None

    url_dict = {}
    for el in elements:
        links = el.find_elements(By.TAG_NAME, "a")  # Get all <a> inside divs
        for link in links:
            url_dict[
                link.get_attribute("text")
                .replace(" ", "_")
                .replace("\n________", "")
                .replace("\n______", "")
            ] = link.get_attribute("href")

    driver.close()

    return url_dict


def clean_cuny_prereqs(text: str, course: str) -> list:
    """looks through the prereq block and returns all the prereqs

    Args:
        text (str): raw text
        course (str): course for the prereqs, used to remove self refrences

    Returns:
        list: list of prereqs
    """

    text = text.split("Not open to")[0]

    pattern = r"\b[A-Z]+ \d+[A-Z]*\b"
    matches = re.findall(pattern, text)

    temp_list = list(set([match.replace(" ", "_") for match in matches]))

    return [match for match in temp_list if match != course]


def get_cuny_course_information(
    url: str, driver: webdriver.Chrome, course: str
) -> dict:
    """gets the information for a course

    Args:
        url (str): url to course webpage
        driver (webdriver.Chrome): headless driver needed to pull information
        course (str): course you are looking at

    Returns:
        dict: standard format for our course information
    """
    # resp = requests.get(url)
    driver.get(url)
    wait = WebDriverWait(driver, 10)

    selector_desc = "#NX3AU > div > div:nth-child(5) > div > div"
    elements = wait.until(
        EC.presence_of_all_elements_located((By.CSS_SELECTOR, selector_desc))
    )
    course_description = elements[0].text

    selector_prq = "#ElFBC > div > div > div"
    selector_prq_2 = "#ElFBC > div > div > div > div"
    elements = driver.find_elements(By.CSS_SELECTOR, selector_prq)
    prerequisites = elements[0].text if elements else ""

    prerequisites += " "

    elements = driver.find_elements(By.CSS_SELECTOR, selector_prq_2)
    prerequisites += elements[0].text if elements else ""

    prerequisites = clean_cuny_prereqs(prerequisites, course)

    return {
        "description": course_description,
        "prerequisites": prerequisites,
    }


def get_cuny_courses_by_department(data: dict) -> dict:
    """Gets all the courses for a department

    Args:
        data (dict): {department:url,...}

    Returns:
        dict: {course:{description:...,prequisites:[...]}}
    """
    options = webdriver.ChromeOptions()
    options.add_argument("--headless")  # Run in headless mode (no UI)
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)

    course_information = {}

    for course, url in data.items():
        try:
            course_information[course] = get_cuny_course_information(
                url, driver, course
            )
        except:
            logging.info(course)

    driver.close()

    return course_information
