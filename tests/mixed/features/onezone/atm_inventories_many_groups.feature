Feature: Inventories multiple groups

  Background:
    Given initial users configuration in "onezone" Onezone service:
            - space-owner-user
            - user1
    And initial groups configuration in "onezone" Onezone service:
        group1:
          owner: user1
    And initial spaces configuration in "onezone" Onezone service:
        space1:
            owner: space-owner-user
            providers:
                - oneprovider-1:
                    storage: posix
                    size: 1000000
    And initial inventories configuration in "onezone" Onezone service:
        inventory1:
            owner: space-owner-user
            users:
              - user1
    
    And users opened [space_owner_browser, browser1] browsers' windows
    And users of [space_owner_browser, browser1] opened [Onezone, Onezone] page
    And users of [space_owner_browser, browser1] logged as [space-owner-user, user1] to [Onezone, Onezone] service

  Scenario: User belonging to large number of groups, that are subgroups of group belonging to inventory, can view all his membership paths
    When user1 creates groups group001, group002, group003, ..., group100, adds user1 to them and adds them as subgroups to group "group1" using REST

    And user of space_owner_browser opens inventory "inventory1" members subpage
    And user of space_owner_browser clicks on "Invite group using token" button in groups list menu in "inventory1" automation members view
    And user of space_owner_browser copies invitation token from modal
    And user of space_owner_browser closes "Invite using token" modal
    And user of space_owner_browser sends copied token to user of browser1
    
    And user of browser1 adds group "group1" to inventory using copied token
    Then user of browser1 sees inventory "inventory1" on inventory list

