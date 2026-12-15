# pylint: disable=line-too-long,no-member

import redcap
import requests

def fetch_records(source_config): # pylint: disable=too-many-locals, too-many-branches
    fetched_records = []

    for project_config in source_config: # pylint: disable=too-many-nested-blocks
        project_id = project_config.get('project_id', None)
        api_token = project_config.get('api_token', None)
        api_url =  project_config.get('api_url', None)

        record_cache = {}

        if api_token is not None and api_url is not None:
            project = redcap.Project(api_url, api_token)

            records = project.export_records()

            for record in records:
                record_id = record.get('record_id', None)
                redcap_repeat_instrument = record.get('redcap_repeat_instrument', None)

                if record_id is not None and redcap_repeat_instrument == '':
                    redcap_record = {
                        'redcap_project_id': project_id,
                        'forms': {},
                        'events': {},
                        'links': {},
                    }

                    for key in record.keys():
                        value = record[key]

                        if value != '':
                            redcap_record[key] = value

                    record_cache[record_id] = redcap_record

                    # fetched_records.append(redcap_record)

            forms = []

            for form in project.export_instruments():
                forms.append(form['instrument_name'])

            form_nexts = {}

            for form in project.export_records(forms=forms):
                form_name = form.get('redcap_repeat_instrument', '')
                record_id = form.get('record_id', '')

                cached_record = record_cache.get(record_id, None)

                if cached_record is not None and form_name != '':
                    form_objs = cached_record['forms'].get(form_name, [])

                    cleaned_form = {}

                    for key in form.keys():
                        value = form[key]

                        if value != '':
                            cleaned_form[key] = value

                    form_objs.append(cleaned_form)

                    cached_record['forms'][form_name] = form_objs

                    record_nexts = form_nexts.get(record_id, {})

                    latest_seq = record_nexts.get(form_name, None)
                    this_seq = form.get('redcap_repeat_instance', 0)

                    if latest_seq is None or this_seq > latest_seq:
                        record_nexts[form_name] = this_seq

                    form_nexts[record_id] = record_nexts

            for form_name in forms:
                for record_id in record_cache.keys():
                    record_nexts = form_nexts.get(record_id, {})

                    latest_seq = record_nexts.get(form_name, 0)

                    try:
                        link = project.export_survey_link(record_id, form_name, repeat_instance=(latest_seq + 1)) # pylint: disable=superfluous-parens

                        record_cache[record_id]['links'][form_name] = link
                    except requests.exceptions.RequestException:
                        pass

        for cached_record_id in record_cache.keys():
            fetched_records.append(record_cache[cached_record_id])

    return fetched_records
