Feature: Redirect to provider test


  Background:
    Given initial users configuration in "onezone" Onezone service:
        - user1
        - user2
    And there are no spaces supported by oneprovider-2 in Onepanel
    And initial spaces configuration in "onezone" Onezone service:
        space1:
          owner: user1
          users:
            - user2
          providers:
            - oneprovider-1:
                storage: posix
                size: 1000000000
            - oneprovider-2:
                storage: posix
                size: 1000000000

    And users opened [browser1, browser2] browsers' windows
    And users of [browser1, browser2] opened [Onezone, Onezone] page
    And user of [browser1, browser2] logged as [user1, user2] to [Onezone, Onezone] service

  Scenario: User is redirected to Onezone providers view using copied link from Oneprovider domain URL
    When user of browser1 clicks on "Data" in the main menu
    And user of browser1 clicks "Providers" of "space1" space in the sidebar
    And user of browser1 clicks on info icon for provider "oneprovider-2" on space providers header tabs and copies its "domain" to the clipboard

    And user of browser1 sends copied "Oneprovider domain" to user of browser2
    And user of browser2 opens "Oneprovider domain" received from user of browser1 without waiting
    Then user of browser2 sees that provider popup for provider "oneprovider-2" has appeared on world map
