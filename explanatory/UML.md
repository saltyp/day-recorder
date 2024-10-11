### Schematic:
```mermaid
classDiagram
    class Controller{
        <<thin>>
        -model
        -view
        +run() //try view.prompt;validate;model.crud;view.show
    }
    class ModelContext{
        <<smart>>
        - queryType: iState
        +ModelContext(initialState)
        +CRUD_ops() // delegates to State
        +changeState(state)
    }
    class View{
        <<dumb>>
        +show(quote)
        +error(msg)
        +get_response(prompt)
    }

    class iState{
        + CRUD_ops()
    }
    class actualState1{
        - model
        + CRUD_ops() //s = new otherState(); context.changeState(s)
        + setModel(model)
    }

    class actualState2{
        - model
        + CRUD_ops() //""
        + setModel(model)
    }

    class unitTest{
    }

    Controller --> ModelContext
    ModelContext --> Controller
    Controller --> View
    View --> Controller
    ModelContext o-- iState
    iState <|-- actualState1
    iState <|-- actualState2

    unitTest --> ModelContext

```
[%
    <!-- class iCrudHandler{
        +setNext(h:iCrudHandler)()
        +handle_CRUD(request)
    }
    class handlerCreateAssocRecord{
        -next: Handler
        +setNext(h:iCrudHandler)()
        +handle_createAssocRecord(request)
    }
    iCrudHandler --o actualState
    handlerCreateAssocRecord --|> iCrudHandler -->
%]

<br>
---

### Explanation/Reasoning:
Goals:
- [ ] Acheieve separation between GUI and Application
    - ie application UI should be able to switch from being commmandline to being web-based without changing the underlying code
    - $\rightarrow$ make BE communicate with UI ***only*** via an


- [X] Chain of Responsibility (CoR) pattern to handle filling in entering record from most general relationship down to actual activity

```mermaid
flowchart LR
	A[choose/enterNew* <br> Category]--> B[choose/enterNew <br> Proj_type]
	B -->C[choose/enterNew <br> Project]
    C -->D[choose/enterNew <br> Activity]
    D -->E[couple <br> acty_id with project]
```
\* with ability to confirm/re-enter/abort

<br>

- [ ] use of Command pattern in order to simplify code : ie create Method object instead of using a class's method

- [X] use of State pattern to avoid too long conditionals, as well as (hoping) reducing/simplifying code since will only have to ask what State it is in in order to present hte correct options

- [x] use of MVC to decouple UI from app logic.



---
