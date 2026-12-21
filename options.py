import link
import readFolder as readF
import ui
from MAGIC_NUMBERS import INVALID_LINK, LINK_NOT_FOUND


def new_link(links, folder_path):
    details = ui.newLink()
    if not details[0].strip():
        return
    error = link.create(details, folder_path)
    if error:
        ui.error(error)
    else:
        ui.showLink(details)


def edit_destination(links, folder_path):
    details = ui.editLink(links)
    if details[0].strip():
        if error := link.editLink(details, folder_path):
            ui.error(error)


def del_link(links, folder_path):
    details = ui.delLink(links)
    if details and details[0].strip():
        if error := link.delLink(details, folder_path):
            ui.error(error)


def edit_shortcode(links, folder_path):
    old, new = ui.editLinkShortcode(links)
    if old.strip() and new.strip():
        if error := link.editShortcode(old, new, None, folder_path):
            ui.error(error)


def show_links_and_destination(links, folder_path):
    with link.lock:
        ui.showlinks([[code, readF.getDestination(code, folder_path)]
                      for code in readF.getLinks(folder_path)])


def show_link_destination(links, folder_path):
    code = ui.showLinkDestination()
    destination = readF.getDestination(code, folder_path)
    if destination == INVALID_LINK:
        ui.error(LINK_NOT_FOUND)
    else:
        ui.showLink([code, destination])
