## Book Court Agent Flow

```mermaid
flowchart TD
    START([START]) --> detect_booking_information
    detect_booking_information["detect_booking_information\nExtract booking date and time from input"]
    detect_booking_information --> check_availability
    check_availability["check_availability\nCheck court availability with the extracted data"]
    check_availability --> prepare_response
    prepare_response["prepare_response\nPrepare the response to user"]
    prepare_response --> send_response
    send_response["send_response\nSend back the response"]
    send_response --> END([END])
```
