Feature: Space overview in Onezone GUI


  Background:
    Given initial users configuration in "onezone" Onezone service:
            - space-owner-user
            - user1
    And initial groups configuration in "onezone" Onezone service:
          group1:
            owner: space-owner-user
            users:
              - user1
            groups:
              - group2
          group2:
            owner: space-owner-user
    And initial spaces configuration in "onezone" Onezone service:
          space1:
            owner: space-owner-user
            groups:
              - group1

    And user opened browser window
    And user of browser opened Onezone page
    And user of browser logged as user1 to Onezone service


  Scenario: User sees space membership information as a member of a group
    When user of browser clicks on "Data" in the main menu
    And user of browser clicks "space1" on the spaces list in the sidebar
    And user of browser clicks "Overview" of "space1" space in the sidebar
    Then user of browser sees 1 direct, 2 effective groups and 1 direct, 2 effective users in space members tile
    And user of browser sees that they belong to the space through "group1" group in space membership tile
