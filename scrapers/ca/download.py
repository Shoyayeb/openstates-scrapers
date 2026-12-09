"""
This file defines functions for importing the CA database dumps in mysql.

The workflow is:
 - Drop & recreate the local capublic database.
 - Inspect the site with regex and determine which files have been updated, if any.
 - For each such file, unzip it & call import.
"""
import os
import re
import glob
import os.path
import subprocess
import logging
import lxml.html
import argparse
import zipfile
from datetime import datetime
from os.path import join, split
from functools import partial
from collections import namedtuple

import requests
import MySQLdb


MYSQL_HOST = os.environ.get("MYSQL_HOST", "localhost")
MYSQL_USER = os.environ.get("MYSQL_USER", "root")
MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "")

BASE_URL = "https://downloads.leginfo.legislature.ca.gov/"


# ----------------------------------------------------------------------------
# Logging config
logger = logging.getLogger("openstates.ca-update")
# logger.setLevel(logging.INFO)

# ch = logging.StreamHandler()
# formatter = logging.Formatter('%(asctime)s - %(message)s',
#                               datefmt='%H:%M:%S')
# ch.setFormatter(formatter)
# logger.addHandler(ch)

# ---------------------------------------------------------------------------
# Miscellaneous db admin commands.


def clean_text(s):
    # replace smart quote characters
    s = re.sub(r"[\u2018\u2019]", "'", s)
    s = re.sub(r"[\u201C\u201D]", '"', s)
    s = s.replace("\xe2\u20ac\u02dc", "'")
    return s


def db_drop():
    """Drop the database."""
    logger.info("dropping capublic...")

    try:
        connection = MySQLdb.connect(
            host=MYSQL_HOST, user=MYSQL_USER, passwd=MYSQL_PASSWORD, db="capublic"
        )
    except MySQLdb._exceptions.OperationalError:
        # The database doesn't exist.
        logger.info("...no such database. Bailing.")
        return

    connection.autocommit(True)
    cursor = connection.cursor()

    cursor.execute("DROP DATABASE IF EXISTS capublic;")

    connection.close()
    logger.info("...done.")


# ---------------------------------------------------------------------------
# Functions for updating the data.
DatRow = namedtuple(
    "DatRow",
    [
        "bill_version_id",
        "bill_id",
        "version_num",
        "bill_version_action_date",
        "bill_version_action",
        "request_num",
        "subject",
        "vote_required",
        "appropriation",
        "fiscal_committee",
        "local_program",
        "substantive_changes",
        "urgency",
        "taxlevy",
        "bill_xml",
        "active_flg",
        "trans_uid",
        "trans_update",
    ],
)


def dat_row_2_tuple(row):
    """Convert a row in the bill_version_tbl.dat file into a
    namedtuple.
    """
    cells = row.split("\t")
    res = []
    for cell in cells:
        if cell.startswith("`") and cell.endswith("`"):
            res.append(cell[1:-1])
        elif cell == "NULL":
            res.append(None)
        else:
            res.append(cell)
    return DatRow(*res)


def encode_or_none(value):
    return value.encode() if value else None


def load_bill_versions(connection):
    """
    Given a data folder, read its BILL_VERSION_TBL.dat file in python,
    construct individual REPLACE statements and execute them one at
    a time. This method is slower that letting mysql do the import,
    but doesn't fail mysteriously.
    """

    sql = """
        REPLACE INTO capublic.bill_version_tbl (
            BILL_VERSION_ID,
            BILL_ID,
            VERSION_NUM,
            BILL_VERSION_ACTION_DATE,
            BILL_VERSION_ACTION,
            REQUEST_NUM,
            SUBJECT,
            VOTE_REQUIRED,
            APPROPRIATION,
            FISCAL_COMMITTEE,
            LOCAL_PROGRAM,
            SUBSTANTIVE_CHANGES,
            URGENCY,
            TAXLEVY,
            BILL_XML,
            ACTIVE_FLG,
            TRANS_UID,
            TRANS_UPDATE)

        VALUES (%s)
        """
    sql = sql % ", ".join(["%s"] * 18)

    cursor = connection.cursor()
    with open("BILL_VERSION_TBL.dat") as f:
        for row in f:
            # The files are supposedly already in utf-8, but with
            # copious bogus characters.
            row = clean_text(row)
            row = dat_row_2_tuple(row)
            with open(row.bill_xml) as f:
                text = f.read()
                text = clean_text(text)
                row = row._replace(bill_xml=text)
                cursor.execute(sql, [encode_or_none(column) for column in row])

    cursor.close()


def load(folder, sql_name=partial(re.compile(r"\.dat$").sub, ".sql")):
    """
    Import into mysql any .dat files located in `folder`.

    First get a list of filenames like *.dat, then for each, execute
    the corresponding .sql file after swapping out windows paths for
    `folder`.

    This function doesn't bother to delete the imported data files
    afterwards; they'll be overwritten within a week, and leaving them
    around makes testing easier (they're huge).
    """

    logger.info("Loading data from %s..." % folder)
    os.chdir(folder)

    connection = MySQLdb.connect(
        host=MYSQL_HOST,
        user=MYSQL_USER,
        passwd=MYSQL_PASSWORD,
        db="capublic",
        local_infile=1,
    )
    connection.autocommit(True)

    filenames = glob.glob("*.dat")

    for filename in filenames:

        # The corresponding sql file is in data/ca/dbadmin
        _, filename = split(filename)
        sql_filename = join("../pubinfo_load", sql_name(filename).lower())
        with open(sql_filename) as f:

            # Swap out windows paths.
            script = f.read().replace(r"c:\\pubinfo\\", folder)

        _, sql_filename = split(sql_filename)
        logger.info("loading " + sql_filename)
        if sql_filename == "bill_version_tbl.sql":
            logger.info("inserting xml files (slow)")
            load_bill_versions(connection)
        else:
            cursor = connection.cursor()
            cursor.execute(script)
            cursor.close()

    connection.close()
    os.chdir("..")
    logging.info("...Done loading from %s" % folder)


def db_create():
    """Create the database"""

    logger.info("Creating capublic...")

    dirname = get_zip("pubinfo_load.zip")
    os.chdir(dirname)

    with open("capublic.sql") as f:
        # Note: apparently MySQLdb can't execute compound SQL statements,
        # so we have to split them up.
        sql_statements = f.read().split(";")

    connection = MySQLdb.connect(
        host=MYSQL_HOST, user=MYSQL_USER, passwd=MYSQL_PASSWORD
    )
    print(f"mysql connection host={MYSQL_HOST}, user={MYSQL_USER}")
    connection.autocommit(True)
    cursor = connection.cursor()

    # MySQL warns in OCD fashion when executing statements relating to
    # a table that doesn't exist yet. Shush, mysql...
    import warnings

    warnings.filterwarnings("ignore", "Unknown table.*")

    for sql in sql_statements:
        # capublic.sql carries `GRANT ALL ON capublic.* TO capublic@'%'
        # IDENTIFIED BY 'capublic'`. Run as root it resets the capublic
        # password to that default on every download; run as a user limited
        # to the capublic schema it fails (1044) and kills the whole load.
        # Access is provisioned once by the operator, never by the data load.
        if sql.strip().upper().startswith("GRANT"):
            continue
        cursor.execute(sql)

    cursor.close()
    connection.close()
    os.chdir("..")


def parse_size(text):
    """The listing's size column ("1.1G", "450K", "302") as bytes, or None."""
    m = re.match(r"^\s*([\d.]+)\s*([KMGT]?)\s*$", text or "", re.IGNORECASE)
    if not m:
        return None
    power = " KMGT".index(m.group(2).upper() or " ")
    return int(float(m.group(1)) * 1024**power)


def get_contents(sizes=None):
    """{filename: date} from the download listing. If *sizes* is a dict it is
    filled with {filename: bytes} from the size column."""
    resp = {}
    html = requests.get(BASE_URL, verify=False).text
    doc = lxml.html.fromstring(html)
    # doc.make_links_absolute(BASE_URL)
    rows = doc.xpath("//table/tr")
    for row in rows[2:]:
        date = row.xpath("string(td[3])").strip()
        if date:
            date = datetime.strptime(date, "%Y-%m-%d %H:%M")
            filename = row.xpath("string(td[2]/a[1]/@href)")
            resp[filename] = date
            if sizes is not None:
                sizes[filename] = parse_size(row.xpath("string(td[4])"))
    return resp


def _check_call(*args):
    logging.info("calling " + " ".join(args))
    subprocess.check_call(args)


def get_zip(filename, max_attempts=3):
    return unpack(download_zip(filename, max_attempts))


def download_zip(filename, max_attempts=3):
    """Download *filename* into the working directory and check the archive."""
    dirname = filename.replace(".zip", "")
    last_err = None
    for attempt in range(1, max_attempts + 1):
        # Remove any stale file/dir from a previous failed run first. Without
        # this, wget writes to filename.1/.2 (it will not overwrite) and the
        # later unzip operates on the old, possibly-truncated download. The
        # -O flag forces the exact output name so there is only ever one file.
        _check_call("rm", "-rf", dirname, filename)
        _check_call(
            "wget", "--no-check-certificate", "-O", filename, BASE_URL + filename
        )
        # The ~800MB CA daily dump has been observed to download corrupt
        # (unzip exits 9: "End-of-central-directory signature not found"),
        # which previously aborted the entire CA load. Validate the archive
        # and retry the download instead of trusting it blindly.
        test = subprocess.run(
            ["unzip", "-t", filename],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
        if test.returncode == 0:
            break
        last_err = test.stderr.decode("utf-8", "replace")[-300:]
        logging.warning(
            f"{filename} failed zip integrity test "
            f"(attempt {attempt}/{max_attempts}): {last_err}"
        )
    else:
        raise RuntimeError(
            f"{filename} still corrupt after {max_attempts} download attempts: "
            f"{last_err}"
        )
    return filename


def unpack(filename):
    dirname = filename.replace(".zip", "")
    _check_call("unzip", filename, "-d", dirname)
    _check_call("rm", "-rf", filename)
    return dirname


# LawSignals ETL-41 and ETL-45. A daily dump is the whole database of the
# CURRENT session only, so its size follows the session: about 1.1 GB late in
# 2025-2026, but 2.0 MB on 2026-12-08 for 2027-2028 (102 bills, the first day
# of bills), and about 1.3 MB with no BILL_TBL.dat at all in the week before
# the session convened on 2026-12-07. A 100 MB floor (ETL-41) therefore threw
# away every daily of the new session and loaded pubinfo_2027.zip, which has
# no bills either, so capublic was empty and both CA sessions scraped nothing.
# What makes a dump usable is that it holds bill rows, so download candidates
# best first and load the first whose BILL_TBL.dat is not empty. Each check
# happens BEFORE capublic is dropped, so with no usable dump the last good
# load stays in place.


def candidates(contents):
    """Dumps worth trying, best first: the daily dumps newest first, then the
    newest full session file (pubinfo_YYYY.zip)."""
    dailies = sorted(
        (f for f in contents if f.startswith("pubinfo_daily_")),
        key=lambda f: contents[f],
        reverse=True,
    )
    sessions = sorted(f for f in contents if re.match(r"^pubinfo_\d{4}\.zip$", f))
    return dailies + sessions[-1:]


def bill_rows_bytes(zip_path):
    """Size of BILL_TBL.dat inside the archive, 0 when it is missing."""
    with zipfile.ZipFile(zip_path) as archive:
        for info in archive.infolist():
            if os.path.basename(info.filename).lower() == "bill_tbl.dat":
                return info.file_size
    return 0


def fetch_usable(contents, fetch=download_zip, bill_bytes=bill_rows_bytes):
    """Download candidates in order and return the first that holds bills."""
    for filename in candidates(contents):
        fetch(filename)
        size = bill_bytes(filename)
        if size > 0:
            logging.info(f"loading {filename}: BILL_TBL.dat is {size} bytes")
            return filename
        logging.warning(f"skipping {filename}: it holds no bill rows")
        if os.path.exists(filename):
            os.remove(filename)
    raise RuntimeError("no CA dump in the listing holds any bill rows")


if __name__ == "__main__":
    my_parser = argparse.ArgumentParser()
    my_parser.add_argument("--year", action="store", type=int)
    args = my_parser.parse_args()
    year = args.year

    if year:
        chosen = download_zip(f"pubinfo_{year}.zip")
    else:
        chosen = fetch_usable(get_contents())
    db_drop()
    db_create()
    load(unpack(chosen))
